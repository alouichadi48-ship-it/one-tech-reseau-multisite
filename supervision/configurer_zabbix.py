"""Declare le reseau One Tech dans Zabbix 7.0 : equipements, carte et alertes.

Variables attendues : ZBX_URL, ZBX_USER, ZBX_PASSWORD, SNMP_AUTH, SNMP_PRIV
"""
import json
import os
import urllib.request

URL = os.environ["ZBX_URL"].rstrip("/") + "/api_jsonrpc.php"
jeton = None

ROUTEURS = {"CORE1": "192.168.10.2", "CORE2": "192.168.10.3",
            "R-NORD": "192.168.20.1", "R-SUD": "192.168.30.1"}
PFSENSE = "192.168.112.138"


def api(methode, **p):
    return appel(methode, p)


def appel(methode, p):
    entetes = {"Content-Type": "application/json-rpc"}
    if jeton:
        entetes["Authorization"] = "Bearer " + jeton
    corps = json.dumps({"jsonrpc": "2.0", "method": methode, "params": p, "id": 1}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL, corps, entetes), timeout=60) as r:
        rep = json.load(r)
    if "error" in rep:
        raise RuntimeError(f"{methode} : {rep['error'].get('data') or rep['error']}")
    return rep["result"]


def modele(nom):
    r = api("template.get", filter={"host": nom}, output=["templateid"])
    if not r:
        raise RuntimeError(f"modele absent : {nom}")
    return {"templateid": r[0]["templateid"]}


def groupe():
    r = api("hostgroup.get", filter={"name": "One Tech"}, output=["groupid"])
    return r[0]["groupid"] if r else api("hostgroup.create", name="One Tech")["groupids"][0]


def hote(nom, **p):
    r = api("host.get", filter={"host": nom}, output=["hostid"])
    return r[0]["hostid"] if r else api("host.create", host=nom, **p)["hostids"][0]


def interface(ip, **p):
    return [{"type": 1, "main": 1, "useip": 1, "ip": ip, "dns": "", "port": "10050", **p}]


def main():
    global jeton
    jeton = api("user.login", username=os.environ["ZBX_USER"], password=os.environ["ZBX_PASSWORD"])
    g = [{"groupid": groupe()}]
    cisco, ping = modele("Cisco IOS by SNMP"), modele("ICMP Ping")
    snmp = {"version": 3, "bulk": 1, "securityname": "zabbix", "securitylevel": 2,
            "authprotocol": 1, "authpassphrase": "{$SNMP_AUTH}",
            "privprotocol": 1, "privpassphrase": "{$SNMP_PRIV}"}
    cles = [{"macro": "{$SNMP_AUTH}", "value": os.environ["SNMP_AUTH"], "type": 1},
            {"macro": "{$SNMP_PRIV}", "value": os.environ["SNMP_PRIV"], "type": 1}]
    ids = {n: hote(n, groups=g, templates=[cisco], macros=cles,
                   interfaces=interface(ip, type=2, port="161", details=snmp))
           for n, ip in ROUTEURS.items()}
    ids["pfSense"] = hote("pfSense", groups=g, templates=[ping], interfaces=interface(PFSENSE))
    ids["SRV-DMZ"] = hote("SRV-DMZ", groups=g, interfaces=interface(PFSENSE))

    # Reponse rapide aux pannes : ping toutes les 10 secondes
    for i in api("item.get", hostids=list(ids.values()), search={"key_": "icmpping"},
                 output=["itemid", "delay"]):
        if i["delay"] != "10s":
            api("item.update", itemid=i["itemid"], delay="10s")

    # Le serveur web repond 401 quand il fonctionne : il demande un mot de passe
    if not api("httptest.get", hostids=ids["SRV-DMZ"], output=["name"]):
        api("httptest.create", name="Site web", hostid=ids["SRV-DMZ"], delay="30s",
            steps=[{"name": "Accueil", "url": f"http://{PFSENSE}/", "status_codes": "401",
                    "timeout": "10s", "no": 1}])
        api("trigger.create", description="Le site web de la DMZ ne repond plus", priority=4,
            expression="min(/SRV-DMZ/web.test.fail[Site web],1m)>0")
    carte(ids)
    print("Equipements :", ", ".join(ids))


def carte(ids):
    if api("map.get", filter={"name": "One Tech"}, output=["name"]):
        return
    icone = {i["name"]: i["imageid"] for i in api("image.get", output=["name"], filter={"imagetype": 1})}
    place = {"pfSense": (390, 40, "Firewall_(64)"), "SRV-DMZ": (640, 40, "Server_(64)"),
             "CORE1": (260, 200, "Router_(64)"), "CORE2": (520, 200, "Router_(64)"),
             "R-NORD": (160, 370, "Router_(64)"), "R-SUD": (620, 370, "Router_(64)")}
    declenche = {}
    for t in api("trigger.get", hostids=list(ids.values()), search={"description": "Unavailable by ICMP ping"},
                 output=["triggerid"], selectHosts=["host"]):
        declenche[t["hosts"][0]["host"]] = t["triggerid"]
    num = {n: str(k + 1) for k, n in enumerate(place)}
    elements = [{"selementid": num[n], "elementtype": 0, "elements": [{"hostid": ids[n]}],
                 "iconid_off": icone[ic], "label": n, "x": x, "y": y} for n, (x, y, ic) in place.items()]
    liens = []
    for a, b in [("pfSense", "SRV-DMZ"), ("pfSense", "CORE1"), ("pfSense", "CORE2"), ("CORE1", "CORE2"),
                 ("CORE1", "R-NORD"), ("CORE1", "R-SUD"), ("CORE2", "R-NORD"), ("CORE2", "R-SUD")]:
        liens.append({"selementid1": num[a], "selementid2": num[b], "color": "2E7D32", "drawtype": 2,
                      "linktriggers": [{"triggerid": declenche[n], "color": "DD0000", "drawtype": 2}
                                       for n in (a, b) if n in declenche]})
    api("map.create", name="One Tech", width=850, height=520, private=0, label_type=0,
        selements=elements, links=liens)


if __name__ == "__main__":
    main()
