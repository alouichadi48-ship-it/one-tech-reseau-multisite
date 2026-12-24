"""Sauvegarde la configuration des routeurs et switches par leur console EVE-NG.

Usage : python sauvegarde.py <adresse EVE-NG>
Les fichiers complets vont dans sauvegardes/ (a garder prive : ils contiennent
les cles). Les differences affichees sont masquees.
"""
import datetime
import difflib
import pathlib
import re
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor

EQUIPEMENTS = {"SRV-DMZ": 2, "SW-SIEGE": 3, "CORE1": 4, "CORE2": 5,
               "R-NORD": 6, "R-SUD": 7, "SW-NORD": 8, "SW-SUD": 9}
PORT_BASE = 32768
DOSSIER = pathlib.Path(__file__).resolve().parent.parent / "sauvegardes"
INVITE = re.compile(rb"[\r\n][\w.-]+(\([\w-]+\))?[>#] ?$")
SECRET = re.compile(r"((?:secret|password|key-string|pre-shared-key(?: local| remote)?|md5)(?: \d)?) \S+$")


def commande(s, texte, delai=20):
    s.sendall(texte.encode() + b"\r")
    recu, fin = b"", time.time() + delai
    while time.time() < fin:
        try:
            recu += s.recv(65536)
        except socket.timeout:
            if INVITE.search(re.sub(rb"\xff[\xfb-\xfe].", b"", recu)):
                return re.sub(rb"\xff[\xfb-\xfe].", b"", recu).decode("ascii", "replace")
    raise TimeoutError(f"pas de reponse a : {texte}")


def lire(hote, nom):
    with socket.create_connection((hote, PORT_BASE + EQUIPEMENTS[nom]), 6) as s:
        s.settimeout(0.4)
        for c in ("", "end", "enable", "terminal length 0"):
            commande(s, c)
        texte = commande(s, "show running-config", 40).replace("\r", "")
    config = re.search(r"^version .*?^end$", texte, re.S | re.M)
    if not config:
        raise ValueError("configuration incomplete")
    return config.group(0) + "\n"


def sauver(hote, nom, dossier, ancien):
    try:
        config = lire(hote, nom)
    except (OSError, ValueError) as e:
        return nom, f"ECHEC : {e}", []
    (dossier / f"{nom}.cfg").write_text(config, encoding="utf-8")
    avant = ancien / f"{nom}.cfg" if ancien else None
    if not avant or not avant.exists():
        return nom, f"{len(config.splitlines())} lignes, premiere sauvegarde", []
    diff = [SECRET.sub(r"\1 ***", l) for l in difflib.unified_diff(
        avant.read_text(encoding="utf-8").splitlines(), config.splitlines(), lineterm="", n=0)
        if l[0] in "+-" and l[:3] not in ("+++", "---")]
    return nom, f"{len(config.splitlines())} lignes, " + (f"{len(diff)} changements" if diff else "aucun changement"), diff


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    DOSSIER.mkdir(exist_ok=True)
    precedents = sorted(d for d in DOSSIER.iterdir() if d.is_dir())
    dossier = DOSSIER / datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dossier.mkdir()
    ancien = precedents[-1] if precedents else None
    with ThreadPoolExecutor(8) as p:
        resultats = list(p.map(lambda n: sauver(sys.argv[1], n, dossier, ancien), EQUIPEMENTS))
    for nom, etat, diff in resultats:
        print(f"{nom:<9} {etat}")
        for l in diff:
            print("          ", l)
    sys.exit(any(e.startswith("ECHEC") for _, e, _ in resultats))


if __name__ == "__main__":
    main()
