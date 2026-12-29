
import csv
import requests

from commun import (
    DELAI,
    PLAN_B,
    VERIFIER_TLS,
    executer,
    param,
    planb
)


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""

    url = f"{param('DNAC_URL')}/dna/system/api/v1/auth/token"

    r = requests.post(
        url,
        auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
        verify=VERIFIER_TLS,
        timeout=DELAI
    )

    r.raise_for_status()

    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """Lit les données depuis Catalyst Center ou depuis le Plan B."""

    if PLAN_B:
        donnees = planb(fichier_planb)
        return donnees["response"]

    url = f"{param('DNAC_URL')}{chemin}"

    def requete():
        r = requests.get(
            url,
            headers={
                "X-Auth-Token": token,
                "Accept": "application/json"
            },
            verify=VERIFIER_TLS,
            timeout=DELAI
        )

        r.raise_for_status()
        return r.json()["response"]

    return executer(requete)


def equipements(token):
    """Récupère la liste des équipements du réseau."""

    return lire(
        "/dna/intent/api/v1/network-device",
        token,
        "dnac_network_device.json"
    )


def afficher_inventaire(liste):
    """Affiche et exporte l'inventaire des équipements."""

    colonnes = [
        "Nom",
        "Adresse IP",
        "Modèle",
        "Version",
        "État"
    ]

    lignes = []

    for equipement in liste:
        lignes.append([
            equipement.get("hostname", "Inconnu"),
            equipement.get("managementIpAddress", "Inconnue"),
            equipement.get("platformId", "Inconnu"),
            equipement.get("softwareVersion", "Inconnue"),
            equipement.get("reachabilityStatus", "Inconnu")
        ])

    # Affichage du tableau dans le terminal
    print("\nINVENTAIRE DU RESEAU")
    print("-" * 95)

    print(
        f"{'Nom':<22} "
        f"{'Adresse IP':<17} "
        f"{'Modèle':<18} "
        f"{'Version':<12} "
        f"{'État'}"
    )

    print("-" * 95)

    for ligne in lignes:
        print(
            f"{ligne[0]:<22} "
            f"{ligne[1]:<17} "
            f"{ligne[2]:<18} "
            f"{ligne[3]:<12} "
            f"{ligne[4]}"
        )

    print("-" * 95)
    print(f"{len(lignes)} équipements")

    # Exportation dans un fichier CSV
    with open(
        "inventaire.csv",
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as fichier:

        writer = csv.writer(fichier, delimiter=";")
        writer.writerow(colonnes)
        writer.writerows(lignes)

    print("Fichier créé : inventaire.csv")


def main():
    """Programme principal."""

    try:
        if PLAN_B:
            print("Mode PLAN B : utilisation des réponses enregistrées.")
            liste = equipements(None)

        else:
            print("Connexion à Catalyst Center...")
            token = executer(jeton)
            liste = equipements(token)

        afficher_inventaire(liste)

    except SystemExit as erreur:
        print(f"\nErreur : {erreur}")

    except (KeyError, ValueError) as erreur:
        print(f"\nErreur dans les données reçues : {erreur}")

    except requests.exceptions.RequestException as erreur:
        print(f"\nErreur de communication : {erreur}")


if __name__ == "__main__":
    main()
