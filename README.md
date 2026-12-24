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
| Supervision (côté Internet du labo) | VM Linux avec Zabbix et Ansible | 192.168.112.0/24 |

## Ce qui est en place

- **HSRP** : CORE1 et CORE2 partagent la passerelle 192.168.10.1. CORE2 prend le relais si CORE1 tombe.
- **OSPF multi-area** avec authentification : zone 0 au centre, zone 1 au Nord, zone 2 au Sud.
- **VPN IPsec** (IKEv2, AES-256, SHA-256, groupe 14) entre les deux agences. Une ACL refuse le trafic non chiffré entre elles.
- **pfSense** entre Internet, le siège et la DMZ, avec publication du serveur web par redirection de port.
- **SSH** sur les routeurs, réservé au réseau du siège et à la machine de supervision.
- **Supervision Zabbix 7.0** : SNMPv3 chiffré sur les quatre routeurs, ping de pfSense, contrôle du site web, carte et alertes.
- **Ansible** : sauvegarde des quatre routeurs en SSH et contrôle du nombre de voisins OSPF.
- **Journaux Syslog** des quatre routeurs envoyés vers un poste.
- **Sauvegarde Python** des huit équipements Cisco par leurs consoles, avec la liste des changements depuis la fois précédente.

## Règles du pare-feu

| Depuis | Vers | Service | Décision |
|---|---|---|---|
| Internet | Serveur web de la DMZ | TCP 80 | Autorisé |
| Machine de supervision | Routeurs | SNMP, SSH, ping | Autorisé |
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

## Supervision et alerte

Zabbix envoie un ping aux routeurs et à pfSense toutes les 10 secondes, et teste le site web toutes les 30 secondes. Voici la carte en temps normal :

![Carte du réseau dans Zabbix, tout fonctionne](captures/06-zabbix-carte.png)

J'ai ensuite éteint CORE1 pour vérifier l'alerte :

| Heure | Événement |
|---|---|
| 14:48:31 | Arrêt de CORE1 |
| 14:49:01 | Alerte Zabbix, 30 secondes après |
| 14:49:29 | Redémarrage de CORE1 |
| 14:49:41 | Alerte fermée |

![Carte pendant la panne de CORE1](captures/07-zabbix-panne-core1.png)

![Alerte dans la liste des problèmes](captures/08-zabbix-alerte.png)

Après le redémarrage, Ansible a retrouvé tous les voisins OSPF : 3 sur chaque routeur central, 2 sur chaque agence.

Les états HSRP, OSPF et VPN sont dans [VERIFICATIONS.md](VERIFICATIONS.md).

## Utiliser les scripts

```
python scripts/sauvegarde.py <adresse EVE-NG>
python scripts/journaux.py
```

Zabbix se lance avec Docker, puis un script y déclare les équipements, la carte et les alertes. Le mot de passe de la base se met dans un fichier `.env` (`DB_PASSWORD=...`) et les autres dans des variables d'environnement, listées en haut du script :

```
docker compose -f supervision/compose.yaml up -d
python3 supervision/configurer_zabbix.py
```

Sauvegarde avec Ansible (collection `cisco.ios`, mot de passe dans `MOT_DE_PASSE_ROUTEURS`) :

```
ansible-playbook -i ansible/inventaire.yml ansible/sauvegarde.yml
```

Les dossiers `sauvegardes/` et `journaux/` restent en local : une configuration complète contient les clés du réseau.

## Contenu

- `configs/` : configurations Cisco. Les mots de passe et les clés sont remplacés par des repères comme `<VPN_PSK>`.
- `VERIFICATIONS.md` : états HSRP, OSPF et VPN relevés sur les routeurs.
- `captures/` : interfaces web d'EVE-NG, de pfSense et de Zabbix.
- `supervision/` : Zabbix sous Docker et sa configuration.
- `ansible/` : inventaire et sauvegarde des routeurs.
- `scripts/` : sauvegarde et réception des journaux.

## Limites

- Le serveur web de la DMZ est un routeur Cisco avec son service HTTP activé, pas un serveur Linux.
- pfSense et le switch du siège sont uniques : leur panne coupe encore l'accès.
- La panne testée est l'arrêt complet de CORE1. La coupure d'un seul lien reste à mesurer.
- Les switches n'ont pas d'adresse d'administration : Ansible et Zabbix ne couvrent que les routeurs. Les switches passent par la sauvegarde en console.
- La machine de supervision est branchée du côté Internet du labo. Sur un réseau réel, elle serait dans un réseau d'administration séparé.
- Les alertes s'affichent dans Zabbix, sans envoi par e-mail.
- Syslog circule en clair.

## Outils

EVE-NG 6.2, Cisco IOS 15.7 (IOL), pfSense 2.6.0, Zabbix 7.0, Docker, Ansible, Python 3. Les images système ne sont pas fournies.
