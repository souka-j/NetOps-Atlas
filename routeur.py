
import sys
import requests
import xml.dom.minidom

from requests.auth import HTTPBasicAuth
from ncclient import manager

from commun import (
    numero_etudiant,
    param,
    DELAI,
    VERIFIER_TLS,
    PLAN_B,
    planb
)


# =====================================================
# 1. PARAMETRES DU ROUTEUR
# =====================================================

HOST = param("XE_HOST")
USER = param("XE_USER")
PASSWORD = param("XE_PASSWORD")

PORT_RESTCONF = int(param("XE_RESTCONF_PORT", "443"))
PORT_NETCONF = int(param("XE_NETCONF_PORT", "830"))

BASE_URL = f"https://{HOST}:{PORT_RESTCONF}/restconf/data"

HEADERS = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json"
}


# =====================================================
# 2. INFORMATIONS DE LA LOOPBACK
# =====================================================

def nom_loopback():
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def description_loopback():
    return f"Projet Atlas - etudiant E{numero_etudiant():02d}"


# =====================================================
# 3. SESSION RESTCONF
# =====================================================

def session_restconf():
    session = requests.Session()
    session.auth = HTTPBasicAuth(USER, PASSWORD)
    session.headers.update(HEADERS)
    session.verify = VERIFIER_TLS
    return session


# =====================================================
# 4. LECTURE DU NOM DU ROUTEUR
# =====================================================

def lire_nom_routeur(session=None):

    if PLAN_B:
        return "Cat8000V - Plan B"

    url = f"{BASE_URL}/Cisco-IOS-XE-native:native/hostname"

    reponse = session.get(url, timeout=DELAI)
    reponse.raise_for_status()

    donnees = reponse.json()

    return donnees.get("Cisco-IOS-XE-native:hostname", "Inconnu")


# =====================================================
# 5. LECTURE DES INTERFACES
# =====================================================

def lire_interfaces(session=None):

    if PLAN_B:
        donnees = planb("restconf_interfaces.json")
    else:
        url = f"{BASE_URL}/ietf-interfaces:interfaces"

        reponse = session.get(url, timeout=DELAI)
        reponse.raise_for_status()

        donnees = reponse.json()

    if isinstance(donnees, list):
        return donnees

    interfaces = donnees.get(
        "ietf-interfaces:interfaces", {}
    )

    if isinstance(interfaces, dict):
        return interfaces.get("interface", [])

    return []


def lire():

    print("\n=== LECTURE DU ROUTEUR ===")

    if PLAN_B:
        print("[PLAN B] Lecture des interfaces simulée.")
        nom = lire_nom_routeur()
        interfaces = lire_interfaces()

    else:
        with session_restconf() as session:
            nom = lire_nom_routeur(session)
            interfaces = lire_interfaces(session)

    print(f"\nRouteur : {nom}\n")

    print(
        f"{'Interface':<22}"
        f"{'Adresse IP':<25}"
        f"{'Active':<12}"
        f"Description"
    )

    print("-" * 90)

    for interface in interfaces:

        nom_interface = interface.get("name", "Inconnu")
        active = interface.get("enabled", False)
        description = interface.get("description", "")

        ipv4 = interface.get("ietf-ip:ipv4", {})
        adresses = ipv4.get("address", [])

        if adresses:
            ip = adresses[0].get("ip", "")
            masque = adresses[0].get("netmask", "")
            adresse = f"{ip}/{masque}"
        else:
            adresse = "Aucune"

        print(
            f"{nom_interface:<22}"
            f"{adresse:<25}"
            f"{str(active):<12}"
            f"{description}"
        )

    return True


# =====================================================
# 6. CREATION DE LA LOOPBACK
# =====================================================

def creer():

    print("\n=== CREATION DE LA LOOPBACK ===")

    nom = nom_loopback()
    adresse = adresse_loopback()

    if PLAN_B:

        print("[PLAN B] Création simulée.")
        print(f"Interface : {nom}")
        print(f"Adresse IP : {adresse}/32")
        print(f"Description : {description_loopback()}")
        print("Création simulée réussie.")

        return True

    url = (
        f"{BASE_URL}/ietf-interfaces:interfaces/"
        f"interface={nom}"
    )

    corps = {
        "ietf-interfaces:interface": {
            "name": nom,
            "description": description_loopback(),
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [
                    {
                        "ip": adresse,
                        "netmask": "255.255.255.255"
                    }
                ]
            }
        }
    }

    with session_restconf() as session:

        reponse = session.put(
            url,
            json=corps,
            timeout=DELAI
        )

    print(f"Code HTTP : {reponse.status_code}")

    if reponse.status_code in (200, 201, 204):
        print(f"{nom} créée ou mise à jour.")
        return True

    reponse.raise_for_status()


# =====================================================
# 7. VERIFICATION DE LA LOOPBACK
# =====================================================

def verifier():

    print("\n=== VERIFICATION DE LA LOOPBACK ===")

    nom = nom_loopback()
    adresse_attendue = adresse_loopback()

    if PLAN_B:

        print("[PLAN B] Vérification simulée.")
        print(f"Interface : {nom}")
        print(f"Adresse attendue : {adresse_attendue}/32")
        print(f"Description : {description_loopback()}")
        print("Vérification simulée réussie.")

        return True

    url = (
        f"{BASE_URL}/ietf-interfaces:interfaces/"
        f"interface={nom}"
    )

    with session_restconf() as session:
        reponse = session.get(url, timeout=DELAI)

    if reponse.status_code == 404:
        print(f"{nom} n'existe pas.")
        return False

    reponse.raise_for_status()

    donnees = reponse.json()

    interface = donnees.get("ietf-interfaces:interface", {})

    if isinstance(interface, list):

        interface = next(
            (
                element for element in interface
                if element.get("name") == nom
            ),
            {}
        )

    elif isinstance(interface, dict):

        if isinstance(interface.get("interface"), list):

            liste = interface["interface"]

            interface = next(
                (
                    element for element in liste
                    if element.get("name") == nom
                ),
                {}
            )

    if not interface:
        print(f"Impossible de récupérer les informations de {nom}.")
        print(donnees)
        return False

    ipv4 = interface.get("ietf-ip:ipv4", {})
    adresses = ipv4.get("address", [])

    adresse_trouvee = (
        adresses[0].get("ip") if adresses else None
    )

    description = interface.get("description", "")

    print(f"Interface : {nom}")
    print(f"Adresse attendue : {adresse_attendue}/32")
    print(f"Adresse trouvée : {adresse_trouvee}")
    print(f"Description : {description}")

    conforme = (
        adresse_trouvee == adresse_attendue
        and description == description_loopback()
    )

    if conforme:
        print("Vérification réussie : configuration conforme.")
    else:
        print("Attention : configuration non conforme.")

    return conforme


# =====================================================
# 8. LECTURE NETCONF
# =====================================================

def netconf():

    print("\n=== LECTURE NETCONF ===")

    nom = nom_loopback()

    if PLAN_B:

        print("[PLAN B] Lecture NETCONF simulée.")

        contenu = f"""<?xml version="1.0" encoding="UTF-8"?>
<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface>
        <name>{nom}</name>
        <description>{description_loopback()}</description>
        <type xmlns:ianaift="urn:ietf:params:xml:ns:yang:iana-if-type">ianaift:softwareLoopback</type>
        <enabled>true</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
            <address>
                <ip>{adresse_loopback()}</ip>
                <netmask>255.255.255.255</netmask>
            </address>
        </ipv4>
    </interface>
</interfaces>
"""

        xml_lisible = xml.dom.minidom.parseString(
            contenu
        ).toprettyxml()

        print(xml_lisible)

        return True

    filtre = f"""
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <interface>
            <name>{nom}</name>
        </interface>
    </interfaces>
    """

    with manager.connect(
        host=HOST,
        port=PORT_NETCONF,
        username=USER,
        password=PASSWORD,
        hostkey_verify=False,
        device_params={"name": "iosxe"},
        allow_agent=False,
        look_for_keys=False,
        timeout=DELAI
    ) as connexion:

        resultat = connexion.get_config(
            source="running",
            filter=("subtree", filtre)
        )

        xml_lisible = xml.dom.minidom.parseString(
            str(resultat.data_xml)
        ).toprettyxml()

        print(xml_lisible)

    return True


# =====================================================
# 9. SUPPRESSION DE LA LOOPBACK
# =====================================================

def supprimer():

    print("\n=== SUPPRESSION DE LA LOOPBACK ===")

    nom = nom_loopback()

    if PLAN_B:

        print("[PLAN B] Suppression simulée.")
        print(f"Interface concernée : {nom}")
        print("Aucune modification réelle du routeur.")

        return True

    url = (
        f"{BASE_URL}/ietf-interfaces:interfaces/"
        f"interface={nom}"
    )

    with session_restconf() as session:
        reponse = session.delete(url, timeout=DELAI)

    if reponse.status_code == 404:
        print(f"{nom} est déjà absente.")
        return True

    reponse.raise_for_status()

    print(
        f"{nom} supprimée. "
        f"Code HTTP : {reponse.status_code}"
    )

    return True


# =====================================================
# 10. NETTOYAGE DE L'ANCIENNE LOOPBACK84
# =====================================================

def nettoyer_ancienne():

    print("\n=== NETTOYAGE DE L'ANCIENNE LOOPBACK84 ===")

    if PLAN_B:
        print("[PLAN B] Nettoyage simulé de Loopback84.")
        return True

    url = (
        f"{BASE_URL}/ietf-interfaces:interfaces/"
        "interface=Loopback84"
    )

    with session_restconf() as session:
        reponse = session.delete(url, timeout=DELAI)

    if reponse.status_code == 404:
        print("Loopback84 est déjà absente.")
        return True

    reponse.raise_for_status()

    print(
        "Ancienne Loopback84 supprimée. "
        f"Code HTTP : {reponse.status_code}"
    )

    return True


# =====================================================
# 11. PROGRAMME PRINCIPAL
# =====================================================

def main():

    actions = {
        "lire": lire,
        "creer": creer,
        "verifier": verifier,
        "netconf": netconf,
        "supprimer": supprimer,
        "nettoyer_ancienne": nettoyer_ancienne
    }

    if len(sys.argv) == 1:

        lire()
        creer()
        verifier()
        netconf()

        return

    if len(sys.argv) != 2 or sys.argv[1] not in actions:

        print(
            "Usage : python routeur.py "
            "[lire|creer|verifier|netconf|supprimer]"
        )

        sys.exit(1)

    try:

        resultat = actions[sys.argv[1]]()

        if resultat is False:
            sys.exit(1)

    except Exception as erreur:

        print(f"\nErreur routeur : {erreur}")
        sys.exit(1)


if __name__ == "__main__":
    main()
