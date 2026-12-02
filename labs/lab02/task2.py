import csv
import json
import logging
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

IP_PATTERN = r"(?:[0-9]{1,3}\.){3}[0-9]{1,3}"
MAC_PATTERN = r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}"


@dataclass
class ARPConflict:
    mac_address: str
    ip_addresses: list[str]
    threat: str = "Possible ARP-Spoofing"


def valid_ip(ip):
    return bool(re.fullmatch(IP_PATTERN, ip)) and all(
        0 <= int(part) <= 255 for part in ip.split(".")
    )


def valid_mac(mac):
    mac = mac.replace("-", ":")
    return bool(re.fullmatch(MAC_PATTERN, mac))


def read_arp_table(path):
    with path.open(encoding="utf-8-sig") as file:
        if path.suffix.lower() == ".csv":
            return list(csv.DictReader(file))

        records = []

        for line in file:
            parts = line.strip().split()

            if len(parts) == 4 and parts[0] != "IP":
                records.append(
                    {
                        "IP Address": parts[0],
                        "MAC Address": parts[1],
                        "Interface": parts[2],
                        "Type": parts[3],
                    }
                )

        return records


def analyze(arp_file, output_json, detect_spoofing, log_file):
    arp_file = Path(arp_file)
    output_json = Path(output_json)
    log_file = Path(log_file)

    log_file.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="[%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )

    try:
        logger.info("Parsing ARP table: %s", arp_file)
        records = read_arp_table(arp_file)

        mac_addresses = defaultdict(set)
        invalid_entries = []
        conflicts = []
        valid_count = 0

        for record in records:
            ip = (record.get("IP Address") or "").strip()
            mac = (record.get("MAC Address") or "").strip()
            mac = mac.lower().replace("-", ":")

            if not valid_ip(ip) or not valid_mac(mac):
                invalid_entries.append(record)
                logger.warning("Invalid entry: %s", record)
                continue

            valid_count += 1
            mac_addresses[mac].add(ip)

        print("\n=== ARP TABLE SUMMARY ===")
        print("Total entries:", len(records))
        print("Valid IP/MAC pairs:", valid_count)
        print("Invalid entries:", len(invalid_entries))

        if detect_spoofing:
            print("\n=== ARP-SPOOFING ANALYSIS ===")

            for mac, ips in mac_addresses.items():
                if len(ips) > 1:
                    conflict = ARPConflict(mac, sorted(ips))
                    conflicts.append(conflict)

                    logger.critical(
                        "MAC conflict: %s -> %s",
                        mac,
                        ", ".join(sorted(ips)),
                    )

                    print("\n[ALERT] Duplicate MAC address!")
                    print("MAC:", mac)
                    print("Associated IP addresses:")

                    for ip in sorted(ips):
                        print("-", ip)

                    print("Possible ARP-Spoofing attack!")

            if not conflicts:
                print("No MAC conflicts detected.")

        report = {
            "total_entries": len(records),
            "valid_entries": valid_count,
            "invalid_entries": invalid_entries,
            "spoofing_detection_enabled": detect_spoofing,
            "conflicts_detected": len(conflicts),
            "conflicts": [asdict(item) for item in conflicts],
        }

        output_json.parent.mkdir(parents=True, exist_ok=True)

        with output_json.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4, ensure_ascii=False)

        logger.info("Report saved to %s", output_json)
        return 0

    except (OSError, ValueError, csv.Error) as error:
        logger.error("Analysis failed: %s", error)
        return 1
