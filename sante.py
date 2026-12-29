
from inventaire import jeton, lire, equipements
from commun import executer, PLAN_B

# Seuil minimal de santé du réseau
SEUIL_SANTE = 80


def sante_reseau(token):
    return lire(
        "/dna/intent/api/v1/network-health",
        token,
        "dnac_network_health.json"
    )


def sante_clients(token):
    return lire(
        "/dna/intent/api/v1/client-health",
        token,
        "dnac_client_health.json"
    )


def incidents(token):
    return lire(
        "/dna/intent/api/v1/issues",
        token,
        "dnac_issues.json"
    )


def generer_rapport():

    print("Récupération des données de santé...")

    token = None if PLAN_B else executer(jeton)

    reseau = sante_reseau(token)
    clients = sante_clients(token)
    liste_incidents = incidents(token)
    liste_equipements = equipements(token)

    # IMPORTANT : reseau est une liste contenant un dictionnaire
    score_reseau = reseau[0].get("healthScore", 0) if reseau else 0

    # Détails de santé des clients
    details_clients = (
        clients[0].get("scoreDetail", [])
        if clients else []
    )

    # Incidents actifs
    incidents_actifs = [
        incident for incident in liste_incidents
        if incident.get("status", "").lower() == "active"
    ]

    # Incidents prioritaires P1 et P2
    incidents_prioritaires = [
        incident for incident in incidents_actifs
        if incident.get("priority") in ("P1", "P2")
    ]

    # Trier les incidents par priorité
    ordre_priorite = {"P1": 1, "P2": 2, "P3": 3}
    incidents_actifs.sort(
        key=lambda x: ordre_priorite.get(x.get("priority"), 4)
    )

    # Génération des alertes
    alertes = []

    if score_reseau < SEUIL_SANTE:
        alertes.append(
            f"Score de santé du réseau faible : {score_reseau}/100"
        )

    for equipement in liste_equipements:
        if equipement.get("reachabilityStatus") == "Unreachable":
            alertes.append(
                f"Équipement inaccessible : {equipement.get('hostname', 'Inconnu')}"
            )

    for incident in incidents_prioritaires:
        alertes.append(
            f"{incident.get('priority')} : {incident.get('name', 'Incident sans nom')}"
        )

    # Construction du rapport
    lignes = []

    lignes.append("# Rapport de santé du réseau")
    lignes.append("")
    lignes.append(f"Seuil de santé utilisé : {SEUIL_SANTE}/100")
    lignes.append("")

    # Partie 1 : Alertes
    lignes.append("## 1. Alertes")

    if alertes:
        for alerte in alertes:
            lignes.append(f"- {alerte}")
    else:
        lignes.append("- Aucune alerte détectée.")

    lignes.append("")

    # Partie 2 : Équipements
    lignes.append("## 2. Équipements")

    lignes.append(f"Nombre total : {len(liste_equipements)}")

    for equipement in liste_equipements:
        nom = equipement.get("hostname", "Inconnu")
        ip = equipement.get("managementIpAddress", "Inconnue")
        etat = equipement.get("reachabilityStatus", "Inconnu")

        lignes.append(f"- {nom} | IP : {ip} | État : {etat}")

    lignes.append("")

    # Partie 3 : Clients
    lignes.append("## 3. Santé des clients")

    if details_clients:
        for detail in details_clients:
            categorie = detail.get("scoreCategory", {})
            type_client = categorie.get("value", "Inconnu")
            score = detail.get("scoreValue", "N/A")
            nombre = detail.get("clientCount", "N/A")

            lignes.append(
                f"- {type_client} : score {score}/100, "
                f"nombre de clients : {nombre}"
            )
    else:
        lignes.append("- Aucune donnée client disponible.")

    lignes.append("")

    # Partie 4 : Incidents ouverts
    lignes.append("## 4. Incidents ouverts")

    if incidents_actifs:
        for incident in incidents_actifs:
            nom = incident.get("name", "Incident sans nom")
            priorite = incident.get("priority", "Inconnue")

            lignes.append(f"- [{priorite}] {nom}")
    else:
        lignes.append("- Aucun incident actif.")

    lignes.append("")

    # Enregistrement du rapport
    with open("rapport_sante.md", "w", encoding="utf-8") as fichier:
        fichier.write("\n".join(lignes))

    print("\nRapport généré avec succès : rapport_sante.md")
    print(f"Score de santé du réseau : {score_reseau}/100")
    print(f"Nombre d'alertes : {len(alertes)}")


if __name__ == "__main__":
    generer_rapport()
