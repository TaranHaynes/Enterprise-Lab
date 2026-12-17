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

## Problems found and fixed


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
2. Follow the build guide in [`docs/`](docs/): create and cable the nodes, set up OOB management, then build HQ Layer 2, HQ Layer 3, WAN and OSPF, the branches, and the services.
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
