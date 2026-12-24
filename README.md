# One Tech : réseau multisite redondant et sécurisé

Pendant mon stage, j'ai travaillé sur un réseau de trois sites reliés par un seul routeur central. Si ce routeur tombait, tout était coupé. J'ai repris l'idée dans un nouveau labo EVE-NG pour corriger cette faiblesse et ajouter une DMZ, un VPN et une vraie politique de pare-feu.

C'est un labo personnel : il ne contient aucune donnée ni configuration de l'entreprise.

![Topologie du labo dans EVE-NG](captures/01-topologie.png)

## Architecture

| Zone | Équipements | Réseau |
|---|---|---|
| Siège | CORE1, CORE2, SW-SIEGE, 2 PC | 192.168.10.0/24 (VLAN 10) |
| Transit vers le pare-feu | CORE1, CORE2, pfSense | 10.0.99.0/24 (VLAN 99) |
| Agence Nord | R-NORD, SW-NORD, 2 PC | 192.168.20.0/24 |
| Agence Sud | R-SUD, SW-SUD, 2 PC | 192.168.30.0/24 |
| DMZ | SRV-DMZ | 172.16.50.0/24 |
| Liaisons entre sites | chaque agence vers les deux routeurs centraux | 10.0.1.0/30, 10.0.1.4/30, 10.0.2.0/30, 10.0.2.4/30 |
| Tunnel VPN | R-NORD, R-SUD | 10.0.100.0/30 |

## Ce qui est en place

- **HSRP** : CORE1 et CORE2 partagent la passerelle 192.168.10.1. CORE2 prend le relais si CORE1 tombe.
- **OSPF multi-area** avec authentification : zone 0 au centre, zone 1 au Nord, zone 2 au Sud.
- **VPN IPsec** (IKEv2, AES-256, SHA-256, groupe 14) entre les deux agences. Une ACL refuse le trafic non chiffré entre elles.
- **pfSense** entre Internet, le siège et la DMZ, avec publication du serveur web par redirection de port.
- **SSH** sur les routeurs, réservé au réseau du siège.
- **Journaux Syslog** des quatre routeurs envoyés vers un poste.
- **Sauvegarde Python** des huit équipements Cisco, avec la liste des changements depuis la fois précédente.

## Règles du pare-feu

| Depuis | Vers | Service | Décision |
|---|---|---|---|
| Internet | Serveur web de la DMZ | TCP 80 | Autorisé |
| Réseaux internes | Serveur web de la DMZ | TCP 80, ping | Autorisé |
| Réseaux internes | Reste de la DMZ | Tout | Bloqué |
| Agences | Administration de pfSense | TCP 443 | Bloqué |
| Réseaux internes | Internet | Tout | Autorisé |
| DMZ | Réseaux internes et pare-feu | Tout | Bloqué |
| DMZ | Internet | Tout | Autorisé |

Règles appliquées au siège et aux agences :

![Règles pfSense du siège](captures/02-pfsense-regles-siege.png)

Règles appliquées à la DMZ :

![Règles pfSense de la DMZ](captures/03-pfsense-regles-dmz.png)

Publication du serveur web :

![Redirection du port 80 vers la DMZ](captures/04-pfsense-nat.png)

## Résultats des tests

Les 16 tests d'accès donnent le résultat attendu :

| Depuis | Passe | Bloqué |
|---|---|---|
| PC du siège | agence Nord, Internet, web de la DMZ, administration de pfSense | port 22 de la DMZ |
| PC agence Nord | agence Sud par le VPN, Internet, web de la DMZ | administration de pfSense |
| PC agence Sud | siège, Internet | administration de pfSense |
| Serveur DMZ | Internet | siège, agence Nord, pare-feu |

Le journal de pfSense montre ces accès bloqués, avec la règle concernée :

![Accès bloqués dans le journal pfSense](captures/05-pfsense-acces-bloques.png)

**Panne de CORE1** : je l'ai éteint pendant que trois PC envoyaient 45 pings chacun.

| Trajet | Minuteurs OSPF 2 s / 8 s, HSRP par défaut | Minuteurs OSPF et HSRP 1 s / 3 s |
|---|---|---|
| Siège vers Internet | 6 perdus | 2 perdus |
| Agence Nord vers agence Sud | 7 perdus | 5 perdus |
| Agence Sud vers siège | 7 perdus | 5 perdus |

Les états HSRP, OSPF et VPN sont dans [VERIFICATIONS.md](VERIFICATIONS.md).

## Utiliser les scripts

```
python scripts/sauvegarde.py <adresse EVE-NG>
python scripts/journaux.py
```

Les dossiers `sauvegardes/` et `journaux/` restent en local : une configuration complète contient les clés du réseau.

## Contenu

- `configs/` : configurations Cisco. Les mots de passe et les clés sont remplacés par des repères comme `<VPN_PSK>`.
- `VERIFICATIONS.md` : états HSRP, OSPF et VPN relevés sur les routeurs.
- `captures/` : interfaces web d'EVE-NG et de pfSense.
- `scripts/` : sauvegarde et réception des journaux.

## Limites

- Le serveur web de la DMZ est un routeur Cisco avec son service HTTP activé, pas un serveur Linux.
- pfSense et le switch du siège sont uniques : leur panne coupe encore l'accès.
- La panne testée est l'arrêt complet de CORE1. La coupure d'un seul lien reste à mesurer.
- La sauvegarde passe par les consoles d'EVE-NG. Sur un réseau réel, il faudrait la faire en SSH.
- Syslog circule en clair, et il n'y a pas encore de supervision de type Zabbix.

## Outils

EVE-NG 6.2, Cisco IOS 15.7 (IOL), pfSense 2.6.0, Python 3. Les images système ne sont pas fournies.
