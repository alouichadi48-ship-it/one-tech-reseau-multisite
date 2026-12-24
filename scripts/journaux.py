"""Recoit les journaux Syslog des routeurs et les range par jour dans journaux/.

Usage : python journaux.py [port]     (5514 par defaut, Ctrl+C pour arreter)
"""
import datetime
import pathlib
import re
import socket
import sys

GRAVITE = ["URGENCE", "ALERTE", "CRITIQUE", "ERREUR", "ATTENTION", "NOTIF", "INFO", "DEBUG"]
DOSSIER = pathlib.Path(__file__).resolve().parent.parent / "journaux"


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5514
    DOSSIER.mkdir(exist_ok=True)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", port))
    s.settimeout(1)
    print(f"En ecoute sur UDP {port}", flush=True)
    while True:
        try:
            donnees, (ip, _) = s.recvfrom(8192)
        except socket.timeout:
            continue
        except KeyboardInterrupt:
            return
        texte = donnees.decode("utf-8", "replace").strip()
        m = re.match(r"<(\d+)>(.*)", texte, re.S)
        niveau, message = (GRAVITE[int(m[1]) % 8], m[2]) if m else ("?", texte)
        t = datetime.datetime.now()
        ligne = f"{t:%Y-%m-%d %H:%M:%S} {ip} {niveau:<9} {message}"
        print(ligne, flush=True)
        with open(DOSSIER / f"{t:%Y-%m-%d}.log", "a", encoding="utf-8") as f:
            f.write(ligne + "\n")


if __name__ == "__main__":
    main()
