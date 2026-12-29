# Projet NetOps Atlas

Outil d'automatisation et de supervision réseau multi-domaines en Python, couvrant :

- **Campus (Cisco Catalyst Center)** : inventaire des équipements et rapport de santé via API REST.
- **Routeur (Cisco IOS XE / Catalyst 8000)** : gestion d'interface `Loopback` via **RESTCONF** et lecture de configuration via **NETCONF**.
- **Datacenter (Cisco ACI / APIC)** : déploiement, vérification et suppression d'un tenant complet via l'API REST APIC.
- **Orchestration CLI** : point d'entrée unifié avec `atlas.py`.
- **Mode hors-ligne (`PLAN_B=1`)** : exécution complète sur des réponses enregistrées dans `planb/` sans accès aux sandboxes.

---

## Structure du projet

```text
atlas-etudiants/
├── atlas.py                 # Point d'entrée CLI (orchestration globale)
├── commun.py                # Utilitaires partagés (.env, PLAN_B, TLS, gestion d'erreurs)
├── inventaire.py            # Inventaire Catalyst Center -> tableau + inventaire.csv
├── sante.py                 # Supervision Catalyst Center -> rapport_sante.md
├── routeur.py               # Gestion Loopback IOS XE (RESTCONF / NETCONF)
├── datacenter.py            # Déploiement et cycle de vie du tenant ACI (APIC)
├── requirements.txt         # Dépendances Python
├── .env.exemple             # Modèle de configuration (à copier en .env)
├── .gitignore               # Fichiers exclus de Git (.env, .venv, CSV, rapport_sante.md…)
├── rapport_sante_seuil100.md # Exemple de rapport généré avec un seuil de 100/100
├── planb/                   # Réponses JSON/XML enregistrées pour le mode hors-ligne (11 fichiers)
└── postman/                 # Collection Postman et requêtes YAML exportées
    ├── Projet_NetOps_Atlas.postman_collection.json
    └── Projet NetOps Atlas/ # 3 dossiers : Catalyst Center, Routeur IOS XE, APIC ACI
```

---

## Prérequis et installation

- **Python 3.10+** (testé avec Python 3.11)
- Dépendances (`requirements.txt`) :
  - `requests>=2.31`
  - `python-dotenv>=1.0`
  - `ncclient>=0.6.15`

### Installation

**Windows (PowerShell)** :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.exemple .env
```

**Linux / macOS** :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.exemple .env
```

---

## Configuration (`.env`)

Complétez le fichier `.env` créé à partir de [`.env.exemple`](./.env.exemple). Ce fichier est ignoré par Git et ne doit **jamais** être publié.

| Variable | Description | Exemple / Défaut |
| --- | --- | --- |
| `ETUDIANT` | Identifiant étudiant (sert à nommer la Loopback et le tenant ACI) | `E84` |
| `DNAC_URL` | URL de la sandbox Catalyst Center | `https://adresse-de-la-sandbox` |
| `DNAC_USER` | Utilisateur Catalyst Center | — |
| `DNAC_PASSWORD` | Mot de passe Catalyst Center | — |
| `XE_HOST` | Hôte ou IP du routeur IOS XE | `adresse-du-routeur` |
| `XE_USER` | Utilisateur IOS XE | — |
| `XE_PASSWORD` | Mot de passe IOS XE | — |
| `XE_RESTCONF_PORT` | Port RESTCONF | `443` |
| `XE_NETCONF_PORT` | Port NETCONF | `830` |
| `APIC_URL` | URL du contrôleur APIC (ACI) | `https://adresse-de-l-apic` |
| `APIC_USER` | Utilisateur APIC | — |
| `APIC_PASSWORD` | Mot de passe APIC | — |
| `PLAN_B` | `1` = réponses locales (`planb/`), `0` = requêtes réelles | `0` |
| `VERIFIER_TLS` | `1` = vérifier les certificats TLS, `0` = ignorer (sandboxes uniquement) | `0` |

> **Sécurité :** `.env` est exclu du suivi Git via `.gitignore` et ne doit jamais être publié. La collection Postman (`postman/Projet_NetOps_Atlas.postman_collection.json` ainsi que les fichiers YAML associés) a été vérifiée : elle n'utilise que des variables vides ou des placeholders (`{{dnac_password}}`, `{{dnac_token}}`, `{{xe_password}}`, `{{apic_password}}`) et ne contient aucun mot de passe réel. `VERIFIER_TLS=0` (ainsi que `hostkey_verify=False` pour NETCONF dans `routeur.py`) est uniquement prévu pour les environnements sandbox — ne jamais utiliser ce réglage en production.

---

## Utilisation rapide (`atlas.py`)

`atlas.py` orchestre les scripts du projet avec un délai maximal de 90 secondes par script et retourne un code de sortie `0` en cas de succès (`1` en cas d'erreur).

```bash
python atlas.py <commande>
```

| Commande | Actions exécutées |
| --- | --- |
| `inventaire` | Exécute `inventaire.py` (affiche le tableau et génère `inventaire.csv`). |
| `sante` | Exécute `sante.py` (génère `rapport_sante.md`). |
| `deployer` | Exécute `routeur.py creer` puis `datacenter.py deployer`. |
| `etat` | Exécute `routeur.py verifier` puis `datacenter.py verifier`. |
| `nettoyer` | Exécute `routeur.py supprimer` puis `datacenter.py supprimer`. |

---

## Utilisation détaillée par module

### 1. Inventaire campus — `inventaire.py`

Se connecte à Catalyst Center (`/dna/system/api/v1/auth/token`), récupère la liste des équipements (`/dna/intent/api/v1/network-device`), l'affiche dans le terminal et l'exporte dans `inventaire.csv` (séparateur `;`, encodage `utf-8-sig`).

```bash
python inventaire.py
```

Colonnes exportées : `Nom`, `Adresse IP`, `Modèle`, `Version`, `État`.

### 2. Rapport de santé — `sante.py`

Interroge les endpoints Catalyst Center suivants :
- `/dna/intent/api/v1/network-health`
- `/dna/intent/api/v1/client-health`
- `/dna/intent/api/v1/issues`
- `/dna/intent/api/v1/network-device`

Génère le fichier `rapport_sante.md` avec un seuil par défaut `SEUIL_SANTE = 80` :
1. **Alertes** : score réseau `< 80`, équipements `Unreachable`, incidents actifs `P1` et `P2`.
2. **Équipements** : nombre total, nom, IP et état de joignabilité.
3. **Santé des clients** : score et nombre par catégorie (`ALL`, `WIRED`, `WIRELESS`, etc.).
4. **Incidents ouverts** : incidents actifs triés par priorité (`P1`, `P2`, `P3`).

```bash
python sante.py
```

### 3. Routeur IOS XE — `routeur.py`

Calcule automatiquement les paramètres de la Loopback à partir de `ETUDIANT` (exemple pour `E84`) :
- **Interface** : `Loopback184` (`100 + numéro`)
- **Adresse IP** : `10.100.84.1/32`
- **Description** : `Projet Atlas - etudiant E84`

```bash
python routeur.py [lire|creer|verifier|netconf|supprimer|nettoyer_ancienne]
```

| Action | Description |
| --- | --- |
| *(sans argument)* | Enchaîne `lire`, `creer`, `verifier` puis `netconf`. |
| `lire` | Lit le hostname et la liste des interfaces via RESTCONF. |
| `creer` | Crée ou met à jour la Loopback (`PUT` RESTCONF). |
| `verifier` | Vérifie la présence, l'IP et la description de la Loopback. |
| `netconf` | Relit la configuration de la Loopback via NETCONF (XML formaté). |
| `supprimer` | Supprime la Loopback du projet via RESTCONF. |
| `nettoyer_ancienne` | Supprime une éventuelle ancienne interface `Loopback84`. |

### 4. Datacenter ACI — `datacenter.py`

Déploie en un seul `POST` sur `/api/mo/uni.json` un modèle ACI complet propre à l'étudiant :

- **Tenant** : `Atlas-<ETUDIANT>` (ex. `Atlas-E84`)
- **VRF** : `vrf-prod`
- **Bridge Domain** : `bd-boutique` (relié à `vrf-prod`, sous-réseau `10.184.1.1/24`)
- **Filtre** : `postgresql` (entrée `tcp-5432`, IP/TCP port `5432`)
- **Contrat** : `web-vers-db` (sujet `sql` lié au filtre `postgresql`)
- **Application Profile** : `boutique`
  - EPG `web` (BD `bd-boutique`, **consomme** `web-vers-db`)
  - EPG `db` (BD `bd-boutique`, **fournit** `web-vers-db`)

```bash
python datacenter.py [lister|deployer|verifier|supprimer]
```

| Action | Description |
| --- | --- |
| *(sans argument)* | Enchaîne `lister`, `deployer` puis `verifier`. |
| `lister` | Liste les tenants présents sur l'APIC. |
| `deployer` | Déploie le tenant `Atlas-<ETUDIANT>` et ses objets enfants. |
| `verifier` | Relit les objets `fvCtx`, `fvBD`, `fvAEPg` et `vzBrCP` du tenant. |
| `supprimer` | Supprime uniquement le tenant `Atlas-<ETUDIANT>`. |

---

## Mode hors-ligne (`PLAN_B=1`)

Les sandboxes distantes n'étant pas accessibles lors des tests de ce projet, les opérations **routeur (IOS XE)** et **datacenter (ACI / APIC)** ont été **simulées** en mode Plan B (`PLAN_B=1`).

En activant `PLAN_B=1` dans `.env`, aucune requête réseau n'est envoyée : les scripts s'appuient sur les fichiers statiques du dossier `planb/` et simulent les opérations de création, vérification et suppression sans modifier d'équipement réel.

- **Catalyst Center** : `dnac_token.json`, `dnac_network_device.json`, `dnac_network_health.json`, `dnac_client_health.json`, `dnac_issues.json`
- **Routeur IOS XE** : `restconf_hostname.json`, `restconf_interfaces.json`, `netconf_loopback.xml`
- **ACI (APIC)** : `aci_login.json`, `aci_tenants.json`, `aci_tenant_contenu.json`

---

## Niveau 5 — Tests d'orchestration (`atlas.py`)

Les 5 commandes d'orchestration de `atlas.py` ont été exécutées en mode Plan B (`PLAN_B=1`, `ETUDIANT=E84`) pour valider l'enchaînement complet des scripts et leurs codes de retour :

| Commande | Scripts appelés | Résultat observé | Code de retour |
| --- | --- | --- | --- |
| `python atlas.py inventaire` | `inventaire.py` | 5 équipements affichés, `inventaire.csv` généré | `0` |
| `python atlas.py sante` | `sante.py` | `rapport_sante.md` généré (score `75/100`, 4 alertes) | `0` |
| `python atlas.py deployer` | `routeur.py creer`, `datacenter.py deployer` | Création simulée de `Loopback184` (`10.100.84.1/32`) et déploiement simulé du tenant `Atlas-E84` | `0` |
| `python atlas.py etat` | `routeur.py verifier`, `datacenter.py verifier` | Vérification simulée de `Loopback184` et relecture de 5 objets ACI (`vrf-prod`, `bd-boutique`, `web-vers-db`, `web`, `db`) | `0` |
| `python atlas.py nettoyer` | `routeur.py supprimer`, `datacenter.py supprimer` | Suppression simulée de `Loopback184` et du tenant `Atlas-E84` | `0` |

> **Remarque :** ces validations confirment le bon fonctionnement de l'orchestrateur CLI, du passage d'arguments, de l'affichage des bilans et de la génération des fichiers en mode simulé. Une fois les sandboxes accessibles, repassez `PLAN_B=0` dans `.env` pour exécuter les requêtes réelles.

---

## Collection Postman

Le dossier [`postman/`](./postman/) contient la collection [`Projet_NetOps_Atlas.postman_collection.json`](./postman/Projet_NetOps_Atlas.postman_collection.json), organisée en trois parties :

1. **Catalyst Center (campus)** : authentification, liste d'équipements, santé réseau/clients, incidents.
2. **Routeur IOS XE (RESTCONF)** : lecture du hostname et des interfaces, cycle CRUD de la Loopback.
3. **APIC (datacenter ACI)** : connexion, liste des tenants, cycle CRUD du tenant.

---

## Fichiers générés

Les sorties suivantes sont générées localement et exclues du suivi Git (via `.gitignore`) :

- `inventaire.csv` : export CSV de l'inventaire Catalyst Center.
- `rapport_sante.md` : rapport Markdown de supervision réseau.

---

## Dépannage

- **Variable manquante** (`Variable XXX absente du fichier .env`) : vérifiez que `.env` existe et contient les clés requises (ou passez `PLAN_B=1`).
- **Erreur `401`** : identifiants refusés — vérifiez `*_USER` et `*_PASSWORD` dans `.env` (les mots de passe des sandboxes peuvent changer à chaque réservation).
- **Timeout / Sandbox injoignable** : le délai par requête est fixé à `DELAI = 15` s dans `commun.py`. Vérifiez l'URL/le VPN, ou activez `PLAN_B=1`.
- **Échec TLS** : vérifiez que `VERIFIER_TLS=0` est bien défini pour les sandboxes à certificats auto-signés.
