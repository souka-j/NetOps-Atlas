
import argparse
import subprocess
import sys
from pathlib import Path


# =====================================================
# PARAMETRES GENERAUX
# =====================================================

DOSSIER = Path(__file__).resolve().parent
PYTHON = sys.executable
DELAI = 90


# =====================================================
# EXECUTION DES SCRIPTS
# =====================================================

def executer_script(fichier, *arguments):
    """
    Exécute un script Python du projet.
    Retourne True si l'exécution réussit.
    """

    chemin = DOSSIER / fichier

    if not chemin.exists():
        print(f"Erreur : fichier {fichier} introuvable.")
        return False

    commande = [PYTHON, str(chemin), *arguments]

    print("\n" + "=" * 60)
    print(f"Exécution : {fichier} {' '.join(arguments)}")
    print("=" * 60)

    try:
        resultat = subprocess.run(
            commande,
            cwd=DOSSIER,
            timeout=DELAI,
            check=False
        )

        if resultat.returncode == 0:
            print(f"\n[OK] {fichier} terminé.")
            return True

        print(
            f"\n[ERREUR] {fichier} a terminé "
            f"avec le code {resultat.returncode}."
        )
        return False

    except subprocess.TimeoutExpired:
        print(f"\n[ERREUR] Délai dépassé pour {fichier}.")
        return False

    except Exception as erreur:
        print(f"\n[ERREUR] {erreur}")
        return False


# =====================================================
# COMMANDE 1 : INVENTAIRE
# =====================================================

def inventaire():
    print("\n========== INVENTAIRE DU RESEAU ==========")

    return executer_script("inventaire.py")


# =====================================================
# COMMANDE 2 : SANTE
# =====================================================

def sante():
    print("\n========== SUPERVISION DU RESEAU ==========")

    return executer_script("sante.py")


# =====================================================
# COMMANDE 3 : DEPLOIEMENT
# =====================================================

def deployer():
    print("\n========== DEPLOIEMENT GLOBAL ATLAS ==========")

    print("\n--- 1. Création de la Loopback sur le routeur ---")
    routeur_ok = executer_script("routeur.py", "creer")

    print("\n--- 2. Déploiement du tenant ACI ---")
    aci_ok = executer_script("datacenter.py", "deployer")

    print("\n========== BILAN DU DEPLOIEMENT ==========")

    print(
        "Routeur : "
        + ("Réussi" if routeur_ok else "Échec")
    )

    print(
        "Datacenter ACI : "
        + ("Réussi" if aci_ok else "Échec")
    )

    return routeur_ok and aci_ok


# =====================================================
# COMMANDE 4 : ETAT
# =====================================================

def etat():
    print("\n========== ETAT GLOBAL DU PROJET ==========")

    print("\n--- 1. Vérification du routeur ---")
    routeur_ok = executer_script("routeur.py", "verifier")

    print("\n--- 2. Vérification du datacenter ACI ---")
    aci_ok = executer_script("datacenter.py", "verifier")

    print("\n========== BILAN DE L'ETAT ==========")

    print(
        "Routeur : "
        + ("Vérification réussie" if routeur_ok else "Non vérifié")
    )

    print(
        "Datacenter ACI : "
        + ("Vérification réussie" if aci_ok else "Non vérifié")
    )

    return routeur_ok and aci_ok


# =====================================================
# COMMANDE 5 : NETTOYAGE
# =====================================================

def nettoyer():
    print("\n========== NETTOYAGE DU PROJET ATLAS ==========")

    print("\n--- 1. Suppression de la Loopback du projet ---")
    routeur_ok = executer_script("routeur.py", "supprimer")

    print("\n--- 2. Suppression du tenant ACI ---")
    aci_ok = executer_script("datacenter.py", "supprimer")

    print("\n========== BILAN DU NETTOYAGE ==========")

    print(
        "Routeur : "
        + ("Nettoyage réussi" if routeur_ok else "Échec")
    )

    print(
        "Datacenter ACI : "
        + ("Nettoyage réussi" if aci_ok else "Échec")
    )

    return routeur_ok and aci_ok


# =====================================================
# PROGRAMME PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "NETOPS ATLAS - Outil d'automatisation "
            "et de supervision du réseau"
        )
    )

    parser.add_argument(
        "commande",
        choices=[
            "inventaire",
            "sante",
            "deployer",
            "etat",
            "nettoyer"
        ],
        help="Commande à exécuter"
    )

    args = parser.parse_args()

    commandes = {
        "inventaire": inventaire,
        "sante": sante,
        "deployer": deployer,
        "etat": etat,
        "nettoyer": nettoyer
    }

    succes = commandes[args.commande]()

    if succes:
        print("\n[ATLAS] Opération terminée.")
        sys.exit(0)
    else:
        print("\n[ATLAS] Opération terminée avec des erreurs.")
        sys.exit(1)


if __name__ == "__main__":
    main()
