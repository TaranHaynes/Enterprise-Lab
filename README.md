[READme.md](https://github.com/user-attachments/files/36480098/READme.md)
# Enterprise Lab: Multi-Site Network in EVE-NG

A three-site enterprise network built and tested in EVE-NG: a redundant HQ campus (core, distribution, access), two branch offices, a simulated ISP, and a separate out-of-band (OOB) management network. Built to practice CCNA-level design, configuration and troubleshooting, then documented so someone else can rebuild it.

**Author:** Taran Haynes | **Version:** 1.0 | **Date:** December 2026

![Topology](Diagram/physical.png/Enterprise-lab-Physical.drawio.png)

## What it demonstrates

| Area | What was built |
|---|---|
| Switching | VLANs 10/20/30/99, 802.1Q trunks with pruned allowed lists, LACP EtherChannel (Po1) between the cores, Rapid PVST+ with Core1 as root and Core2 as secondary root |
| First-hop redundancy | HSRPv2 on all four HQ VLANs: Core1 active (priority 110, preempt), Core2 standby |
| Routing | Multi-area OSPF: Area 0 backbone (cores, HQ-Edge, ISP-R1), Area 1 (Branch A) and Area 2 (Branch B) with the branch routers as ABRs; passive interfaces on user networks; default route originated by HQ-Edge |
| Branch design | Router-on-a-stick (802.1Q subinterfaces) for VLANs 10, 20 and 99 at each branch |
| Services | DHCP server on HQ-Edge with relay from the cores, local DHCP on each branch router, NAT/PAT on HQ-Edge, NTP, syslog and SNMP to a Linux server |
| Management | OOB network that is separate from OSPF and production VLANs, so management still works when routing is broken |
| Automation | Python and Netmiko script that backs up all 12 device configs and strips secrets |

## Topology

The lab has 12 Cisco IOL devices, 3 virtual PCs and 1 Linux server.

| Site | Devices |
|---|---|
| HQ | Core1, Core2 (L3 switches), Dist1, Dist2, Acc1, Acc2 (L2 switches), HQ-Edge (router), SRV1 (Ubuntu server), PC1 |
| ISP | ISP-R1 (simulated internet) |
| Branch A | BrA-R1, BrA-SW1, BrA-PC1 |
| Branch B | BrB-R1, BrB-SW1, BrB-PC1 |
| Management | OOB-SW (unmanaged IOL L2 switch), Cloud0 (pnet0), Admin PC |

The diagrams in [`diagrams/`](diagrams/) are drawn in draw.io, one page each:

- **Physical:** links, ports and trunk VLAN lists
- **Logical:** OSPF areas, /30 links, HSRP and subnets
- **Management:** OOB network and device addresses
- **Services:** DHCP, NAT, NTP, syslog and SNMP

## Addressing

| Purpose | Range |
|---|---|
| Loopbacks and OSPF router IDs | 10.0.254.0/24 (Core1 .1, Core2 .2, HQ-Edge .3, ISP-R1 .10, BrA-R1 .11, BrB-R1 .12) |
| Routed and WAN links | 10.0.255.0/30 through 10.0.255.16/30 |
| HQ VLANs 10 / 20 / 30 / 99 | 10.0.0.0/24, 10.0.1.0/24, 10.0.2.0/24, 10.0.3.0/24 (gateway .1 is the HSRP VIP) |
| Branch A | 10.0.4.0/25 (users), 10.0.4.128/26 (voice), 10.0.4.192/27 (management) |
| Branch B | 10.0.5.0/25 (users), 10.0.5.128/26 (voice), 10.0.5.192/27 (management) |
| OOB management | Your EVE-NG NAT subnet, host numbers .101 to .112 |

## Verification

"Expected result" is what a correct build shows. "Status" is what I have confirmed on this lab. Change a status to Verified only after you run the test and see that result.

### Routing and switching

| Test | Command | Expected result | Status |
|---|---|---|---|
| OSPF adjacencies | `show ip ospf neighbor` on HQ-Edge | Core1, Core2 and ISP-R1 all in state FULL (point-to-point links, so no DR/BDR) | Run and confirm |
| Branch routers are ABRs | `show ip ospf` on BrA-R1 and BrB-R1 | "It is an area border router", with Area 0 plus Area 1 (BrA) or Area 2 (BrB) | Run and confirm |
| Inter-area routes | `show ip route ospf` on HQ-Edge | `O IA` routes for 10.0.4.0/25, 10.0.4.128/26, 10.0.4.192/27 and the 10.0.5.x equivalents; no OOB subnet | Run and confirm |
| Default route | `show ip route 0.0.0.0` on BrB-R1 | `O*E2 0.0.0.0/0` via 10.0.255.17 (originated by HQ-Edge) | Run and confirm |
| HSRP | `show standby brief` on Core1 and Core2 | Core1 Active, Core2 Standby, for groups 10, 20, 30 and 99, VIP .1 in each subnet | Run and confirm |
| Spanning-tree root | `show spanning-tree vlan 10` on Core1 | "This bridge is the root" | Run and confirm |
| EtherChannel | `show etherchannel summary` on a core | `Po1(SU)` with `Et0/0(P)` and `Et0/1(P)` | Run and confirm |
| Trunks | `show interfaces trunk` on each switch | HQ trunks allow 10,20,30,99; branch trunks allow 10,20,99; every VLAN forwarding | Run and confirm |

### Services

| Test | Command | Expected result | Status |
|---|---|---|---|
| DHCP | `ip dhcp` on PC1, BrA-PC1 and BrB-PC1 | PC1 gets 10.0.0.x (gateway 10.0.0.1); BrA-PC1 gets 10.0.4.x (gateway 10.0.4.1); BrB-PC1 gets 10.0.5.x (gateway 10.0.5.1) | Run and confirm |
| NAT/PAT | `show ip nat translations` on HQ-Edge after PC1 pings 198.51.100.1 | PC1's 10.0.0.x address translated to 10.0.255.9 | Run and confirm |
| NTP | `show ntp associations` on any device | 10.0.2.10 listed, with `*` once synced (this can take several minutes) | Run and confirm |
| Syslog | `sudo tail -20 /var/log/syslog` on SRV1 after a shut/no shut on a device | Interface up/down messages from the device's address | Verified for Acc1; add the others |
| SNMP | `snmpget -v2c -c LAB-RO 10.0.254.1 1.3.6.1.2.1.1.5.0` on SRV1 | The device hostname in the reply | Verified for Core1 and BrB-R1 |

### Management and automation

| Test | Command | Expected result | Status |
|---|---|---|---|
| OOB reachability and SSH | `ssh netadmin@<OOB IP>` from the Admin PC | Login prompt, then the device's `#` prompt | Verified (all 12 reached by the backup script) |
| Config backup | `py scripts/backup_configs.py` | "12 saved, 0 failed" and 12 files in `configs/` | Verified |

### Failure tests

| Test | What I do | Expected result | Status |
|---|---|---|---|
| HSRP failover | Shut `interface vlan 10` on Core1 | Core2 becomes Active for group 10 and a continuous ping from PC1 recovers; after `no shutdown`, Core1 takes it back (preempt) | Run and confirm |
| Core uplink loss | Shut Core1 `e1/0` | OSPF reconverges and traffic reaches HQ-Edge through Core2 over Po1 | Run and confirm |
| Po1 member loss | Shut Core1 `e0/0` | `Po1(SU)` remains with only `Et0/1(P)`; HSRP unchanged | Run and confirm |
| Access redundancy | Shut Dist1 `e1/0` | A few dropped pings, then PC1 recovers through Dist2; Acc1 root port moves to `e0/1` | Run and confirm |
| OOB independence | `shutdown` under `router ospf 1` on HQ-Edge | OSPF neighbours drop and branch pings fail, but SSH to all 12 devices over OOB still works; after `no shutdown`, neighbours return to FULL | Run and confirm |

## Problems found and fixed

| Symptom | Cause | Fix | Check after the fix |
|---|---|---|---|
| Access and branch switches could ping their own VLAN but not SRV1 | The IOL L2 image runs with `ip routing` on, so the switch ignores `ip default-gateway` | `no ip routing` on every Dist, Acc and branch switch (not the cores) | `show ip route` lists a gateway of last resort; `ping 10.0.2.10` replies |
| SRV1 could not ping its gateway 10.0.2.1 | Acc2 `e0/2` was in VLAN 10 instead of VLAN 30 | `switchport access vlan 30` on Acc2 `e0/2` | `ping 10.0.2.1` replies from SRV1 |
| BrA-SW1 could not reach SRV1 and `Vlan99` was down/down | VLAN 99 was missing or not forwarding on the trunk to BrA-R1 | Create VLAN 99 and allow it on the trunk; confirm `Ethernet0/1.99` on BrA-R1 | `show ip interface brief` shows `Vlan99` up/up; `ping 10.0.4.193` replies |
| SRV1 behaved erratically after adding a temporary NIC | The second NIC picked up the same static address and a second default route | Remove the NIC and its profile; keep one default route | `ip route` shows one `default via 10.0.2.1 dev ens3` |
| `ssh` from Windows failed with "no matching key exchange method" | IOL images only offer legacy SSH algorithms | `ssh_config` entry allowing `diffie-hellman-group14-sha1`, `ssh-rsa` and `hmac-sha1` | Plain `ssh netadmin@<OOB IP>` reaches the login prompt |
| Netmiko failed on all 12 devices with "no acceptable kex algorithm" | Paramiko 5.x no longer supports the SHA-1 key exchange these images use | `pip install "paramiko==3.5.1"` | The backup script reports 12 saved, 0 failed |
| `snmpwalk` returned "Unknown Object Identifier" | MIB files are not installed on the server | Use the numeric OID `1.3.6.1.2.1.1.5.0` | The reply shows the device hostname |

## Repository layout

```
enterprise-lab/
  README.md
  diagrams/        draw.io file and PNG exports, plus the EVE-NG screenshot
  configs/         cleaned running configs, one file per device
  scripts/         backup_configs.py
  docs/            step-by-step build guide
```

## Rebuilding it

1. Install EVE-NG (the free Community edition works) and add Cisco IOL L2 and L3 images, a Linux server image and a licence file.
2. Follow the build guide in [`docs/`]([docs/Enterprise_Lab_EVE-NG_Build_Guide.pdf](https://github.com/TaranHaynes/Enterprise-Lab/blob/925f79829004c83594722153c2323a8c76c0d77e/docs/Enterprise%20Lab%20EVE-NG%20Build%20Guide.pdf)): create and cable the nodes, set up OOB management, then build HQ Layer 2, HQ Layer 3, WAN and OSPF, the branches, and the services.
3. Verify each phase before moving on.

## Backing up the configs

```
py -m pip install netmiko "paramiko==3.5.1"
py scripts/backup_configs.py
```

The script asks for the device password and does not store it. It connects to each device's OOB address, saves its running config, and removes `enable secret`, `username` and SNMP community lines before writing the file.

Set `OOB_SUBNET` at the top of the script to match your own network.

## Security notes

- All credentials, SNMP community strings and addresses here are lab values. None are real.
- Secrets are stripped from the published configs. Review any file before you commit it.
- The OOB addresses are specific to my EVE-NG NAT network, so use your own subnet.

## Tools

EVE-NG, Cisco IOL, Ubuntu Server (chrony, rsyslog, snmpd), draw.io, Python, Netmiko.
