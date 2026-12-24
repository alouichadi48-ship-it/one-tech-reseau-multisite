# Vérifications sur les routeurs

Sorties des commandes relevées dans les consoles du labo.

## CORE1 : `show standby brief`

```
                     P indicates configured to preempt.
                     |
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Et0/0.10    10   110 P Active  local           192.168.10.3    192.168.10.1
Et0/0.99    99   110 P Active  local           10.0.99.3       10.0.99.254
```

## CORE1 : `show ip ospf neighbor`

```
Neighbor ID     Pri   State           Dead Time   Address         Interface
10.255.0.12       0   FULL/  -        00:00:02    10.0.1.6        Ethernet0/2
10.255.0.11       0   FULL/  -        00:00:02    10.0.1.2        Ethernet0/1
10.255.0.2        1   FULL/DR         00:00:02    10.0.99.3       Ethernet0/0.99
```

## CORE2 : `show standby brief`

```
                     P indicates configured to preempt.
                     |
Interface   Grp  Pri P State   Active          Standby         Virtual IP
Et0/0.10    10   100   Standby 192.168.10.2    local           192.168.10.1
Et0/0.99    99   100   Standby 10.0.99.2       local           10.0.99.254
```

## R-NORD : `ping 192.168.30.1 source 192.168.20.1`

```
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to 192.168.30.1, timeout is 2 seconds:
Packet sent with a source address of 192.168.20.1
!!!!!
Success rate is 100 percent (5/5), round-trip min/avg/max = 3/4/6 ms
```

## R-NORD : `show ip route ospf | begin Gateway`

```
Gateway of last resort is 10.0.2.1 to network 0.0.0.0

O*E2  0.0.0.0/0 [110/10] via 10.0.2.1, 00:13:15, Ethernet0/2
                [110/10] via 10.0.1.1, 00:13:15, Ethernet0/1
      10.0.0.0/8 is variably subnetted, 13 subnets, 3 masks
O        10.0.1.4/30 [110/20] via 10.0.1.1, 00:13:15, Ethernet0/1
O        10.0.2.4/30 [110/20] via 10.0.2.1, 00:25:12, Ethernet0/2
O        10.0.99.0/24 [110/20] via 10.0.2.1, 00:14:54, Ethernet0/2
                      [110/20] via 10.0.1.1, 00:13:15, Ethernet0/1
O        10.255.0.1/32 [110/11] via 10.0.1.1, 00:13:15, Ethernet0/1
O        10.255.0.2/32 [110/11] via 10.0.2.1, 00:25:12, Ethernet0/2
O        10.255.0.12/32 [110/21] via 10.0.2.1, 00:25:12, Ethernet0/2
                        [110/21] via 10.0.1.1, 00:13:15, Ethernet0/1
O     192.168.10.0/24 [110/20] via 10.0.2.1, 00:25:12, Ethernet0/2
                      [110/20] via 10.0.1.1, 00:13:15, Ethernet0/1
```

## R-NORD : `show crypto ikev2 sa`

```
 IPv4 Crypto IKEv2  SA

Tunnel-id Local                 Remote                fvrf/ivrf            Status
1         10.255.0.11/500       10.255.0.12/500       none/none            READY
      Encr: AES-CBC, keysize: 256, PRF: SHA256, Hash: SHA256, DH Grp:14, Auth sign: PSK, Auth verify: PSK
      Life/Active Time: 86400/1500 sec

 IPv6 Crypto IKEv2  SA
```

## R-NORD : `show crypto ipsec sa | include encaps|decaps|transform`

```
    #pkts encaps: 104, #pkts encrypt: 104, #pkts digest: 104
    #pkts decaps: 92, #pkts decrypt: 92, #pkts verify: 92
        transform: esp-256-aes esp-sha256-hmac ,
        transform: esp-256-aes esp-sha256-hmac ,
```

## R-SUD : `show ip route static | begin Gateway`

```
Gateway of last resort is 10.0.2.5 to network 0.0.0.0

S     192.168.20.0/24 [1/0] via 10.0.100.1, Tunnel0
```
