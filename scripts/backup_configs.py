"""Back up the running config of every Enterprise Lab device over the OOB network.

Run:  py backup_configs.py
Saves one cleaned .txt file per device into a "configs" folder next to this script.
Secrets (enable secret, usernames, SNMP community strings) are removed before saving,
so the files are safe to publish.
"""

import getpass
import re
from pathlib import Path

from netmiko import ConnectHandler

# ---- Edit these two if your lab differs ----------------------------------
OOB_SUBNET = "192.168.23"      # first three octets of your VMnet8 / OOB network
USERNAME = "netadmin"
# --------------------------------------------------------------------------

# Device name -> last octet of its OOB address (from the Management page)
DEVICES = {
    "Core1": 101,
    "Core2": 102,
    "Dist1": 103,
    "Dist2": 104,
    "Acc1": 105,
    "Acc2": 106,
    "HQ-Edge": 107,
    "ISP-R1": 108,
    "BrA-R1": 109,
    "BrA-SW1": 110,
    "BrB-R1": 111,
    "BrB-SW1": 112,
}

# Lines removed from every saved config
DROP_PATTERNS = [
    r"^enable (secret|password)\b",
    r"^username\b",
    r"^snmp-server community\b",
    r"^Building configuration",
    r"^Current configuration",
    r"^! Last configuration change",
    r"^! NVRAM config last updated",
    r"^! No configuration change since last restart",
    r"^ntp clock-period\b",
]
DROP_RE = re.compile("|".join(DROP_PATTERNS))


# "snmp-server host 10.0.2.10 version 2c LAB-RO" also carries the community string
SNMP_HOST_RE = re.compile(r"^(snmp-server host \S+ (?:(?:informs|traps) )?(?:version \S+ )?)\S+")


def clean(config: str) -> str:
    """Remove secrets and noisy lines, keep everything else."""
    kept = []
    for line in config.splitlines():
        if DROP_RE.match(line):
            continue
        kept.append(SNMP_HOST_RE.sub(r"\1<removed>", line))
    return "\n".join(kept).strip() + "\n"


def backup_device(name: str, host: str, password: str, out_dir: Path) -> None:
    conn = ConnectHandler(
        device_type="cisco_ios",
        host=host,
        username=USERNAME,
        password=password,
        secret=password,          # enable secret is the same lab password
        conn_timeout=30,
        auth_timeout=30,
        banner_timeout=30,
    )
    try:
        conn.enable()
        raw = conn.send_command("show running-config", read_timeout=90)
    finally:
        conn.disconnect()
    (out_dir / f"{name}.txt").write_text(clean(raw), encoding="utf-8")


def main() -> None:
    password = getpass.getpass(f"Password for {USERNAME}: ")
    out_dir = Path(__file__).resolve().parent / "configs"
    out_dir.mkdir(exist_ok=True)

    ok, failed = [], []
    for name, octet in DEVICES.items():
        host = f"{OOB_SUBNET}.{octet}"
        print(f"{name:8} {host:16} ", end="", flush=True)
        try:
            backup_device(name, host, password, out_dir)
            print("saved")
            ok.append(name)
        except Exception as exc:  # keep going so one bad device doesn't stop the run
            first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
            print(f"FAILED: {first_line}")
            failed.append(name)

    print(f"\nDone. {len(ok)} saved, {len(failed)} failed.")
    if failed:
        print("Failed:", ", ".join(failed))
    print(f"Files are in: {out_dir}")


if __name__ == "__main__":
    main()
