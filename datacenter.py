
import json
import os
import requests

from commun import PLAN_B, VERIFIER_TLS, ETUDIANT, numero_etudiant, planb, param

# --------------------------------------------------
# Paramètres du projet
# --------------------------------------------------

TENANT = f"Atlas-{ETUDIANT}"
VRF = "vrf-prod"
BD = "bd-boutique"
APP = "boutique"
CONTRAT = "web-vers-db"
FILTRE = "postgresql"
SOUS_RESEAU = f"10.184.1.1/24"

DELAI = 15


# --------------------------------------------------
# 1. Connexion à l'APIC
# --------------------------------------------------

def connexion():
    """Ouvre une session authentifiée avec l'APIC."""

    if PLAN_B:
        print("Mode Plan B : connexion APIC simulée.")
        return requests.Session()

    url = param("APIC_URL").rstrip("/")
    utilisateur = param("APIC_USER")
    mot_de_passe = param("APIC_PASSWORD")

    session = requests.Session()
    session.verify = VERIFIER_TLS

    corps = {
        "aaaUser": {
            "attributes": {
                "name": utilisateur,
                "pwd": mot_de_passe
            }
        }
    }

    reponse = session.post(
        f"{url}/api/aaaLogin.json",
        json=corps,
        timeout=DELAI
    )
    reponse.raise_for_status()

    print("Connexion APIC réussie.")
    return session


# --------------------------------------------------
# 2. Lister les tenants
# --------------------------------------------------

def lister_tenants(session):
    """Retourne les noms des tenants disponibles."""

    if PLAN_B:
        donnees = planb("aci_tenants.json")
    else:
        url = param("APIC_URL").rstrip("/")
        reponse = session.get(
            f"{url}/api/class/fvTenant.json",
            timeout=DELAI
        )
        reponse.raise_for_status()
        donnees = reponse.json()

    tenants = []

    for element in donnees.get("imdata", []):
        attributs = element.get("fvTenant", {}).get("attributes", {})
        nom = attributs.get("name")

        if nom:
            tenants.append(nom)

    print("\nListe des tenants :")
    for nom in tenants:
        print(f"- {nom}")

    return tenants


# --------------------------------------------------
# 3. Construire le modèle complet du tenant
# --------------------------------------------------

def modele_tenant():
    """Construit le modèle ACI complet du projet Atlas."""

    return {
        "fvTenant": {
            "attributes": {
                "name": TENANT,
                "descr": f"Projet NetOps, etudiant {ETUDIANT}"
            },
            "children": [
                {
                    "fvCtx": {
                        "attributes": {
                            "name": VRF
                        }
                    }
                },
                {
                    "fvBD": {
                        "attributes": {
                            "name": BD
                        },
                        "children": [
                            {
                                "fvRsCtx": {
                                    "attributes": {
                                        "tnFvCtxName": VRF
                                    }
                                }
                            },
                            {
                                "fvSubnet": {
                                    "attributes": {
                                        "ip": SOUS_RESEAU
                                    }
                                }
                            }
                        ]
                    }
                },
                {
                    "vzFilter": {
                        "attributes": {
                            "name": FILTRE
                        },
                        "children": [
                            {
                                "vzEntry": {
                                    "attributes": {
                                        "name": "tcp-5432",
                                        "etherT": "ip",
                                        "prot": "tcp",
                                        "dFromPort": "5432",
                                        "dToPort": "5432"
                                    }
                                }
                            }
                        ]
                    }
                },
                {
                    "vzBrCP": {
                        "attributes": {
                            "name": CONTRAT
                        },
                        "children": [
                            {
                                "vzSubj": {
                                    "attributes": {
                                        "name": "sql"
                                    },
                                    "children": [
                                        {
                                            "vzRsSubjFiltAtt": {
                                                "attributes": {
                                                    "tnVzFilterName": FILTRE
                                                }
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                },
                {
                    "fvAp": {
                        "attributes": {
                            "name": APP
                        },
                        "children": [
                            {
                                "fvAEPg": {
                                    "attributes": {
                                        "name": "web"
                                    },
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": BD
                                                }
                                            }
                                        },
                                        {
                                            "fvRsCons": {
                                                "attributes": {
                                                    "tnVzBrCPName": CONTRAT
                                                }
                                            }
                                        }
                                    ]
                                }
                            },
                            {
                                "fvAEPg": {
                                    "attributes": {
                                        "name": "db"
                                    },
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": BD
                                                }
                                            }
                                        },
                                        {
                                            "fvRsProv": {
                                                "attributes": {
                                                    "tnVzBrCPName": CONTRAT
                                                }
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                }
            ]
        }
    }


# --------------------------------------------------
# 4. Déployer le tenant
# --------------------------------------------------

def deployer(session):
    """Déploie le modèle complet en un seul POST."""

    modele = modele_tenant()

    if PLAN_B:
        print(f"\n[PLAN B] Déploiement simulé du tenant {TENANT}.")
        print("Modèle ACI préparé correctement.")
        print("Objets prévus : VRF, BD, subnet, filtre, contrat, AP et 2 EPG.")
        return

    url = param("APIC_URL").rstrip("/")
    reponse = session.post(
        f"{url}/api/mo/uni.json",
        json=modele,
        timeout=DELAI
    )
    reponse.raise_for_status()

    print(f"Tenant {TENANT} déployé (HTTP {reponse.status_code}).")


# --------------------------------------------------
# 5. Vérifier le tenant
# --------------------------------------------------

def verifier(session):
    """Relit les objets du tenant et affiche leur présence."""

    if PLAN_B:
        donnees = planb("aci_tenant_contenu.json")
    else:
        url = param("APIC_URL").rstrip("/")
        chemin = (
            f"{url}/api/mo/uni/tn-{TENANT}.json"
            "?query-target=subtree"
            "&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP"
        )

        reponse = session.get(chemin, timeout=DELAI)
        reponse.raise_for_status()
        donnees = reponse.json()

    print(f"\nVérification du tenant {TENANT} :")

    objets = []

    for element in donnees.get("imdata", []):
        for classe, contenu in element.items():
            nom = contenu.get("attributes", {}).get("name", "inconnu")
            objets.append((classe, nom))

    for classe, nom in objets:
        print(f"- {classe} : {nom}")

    print(f"\nNombre d'objets relus : {len(objets)}")

    return objets


# --------------------------------------------------
# 6. Supprimer le tenant
# --------------------------------------------------

def supprimer(session):
    """Supprime uniquement le tenant de l'étudiant."""

    if PLAN_B:
        print(
            f"\n[PLAN B] Suppression simulée de {TENANT}."
        )
        print("Aucune modification réelle de l'APIC en mode Plan B.")
        return

    url = param("APIC_URL").rstrip("/")
    chemin = f"{url}/api/mo/uni/tn-{TENANT}.json"

    reponse = session.delete(chemin, timeout=DELAI)

    if reponse.status_code == 404:
        print(f"Le tenant {TENANT} est déjà absent.")
        return

    reponse.raise_for_status()
    print(f"Tenant {TENANT} supprimé (HTTP {reponse.status_code}).")


# --------------------------------------------------
# Programme principal
# --------------------------------------------------

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Gestion du datacenter ACI - Projet NetOps Atlas"
    )

    parser.add_argument(
        "action",
        nargs="?",
        choices=["lister", "deployer", "verifier", "supprimer"],
        help="Action à effectuer sur le tenant ACI"
    )

    args = parser.parse_args()

    session = connexion()

    if args.action == "lister":
        lister_tenants(session)

    elif args.action == "deployer":
        deployer(session)

    elif args.action == "verifier":
        verifier(session)

    elif args.action == "supprimer":
        supprimer(session)

    else:
        lister_tenants(session)
        deployer(session)
        verifier(session)

    session.close()


if __name__ == "__main__":
    main()
