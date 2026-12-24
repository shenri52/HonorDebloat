"""Export reports without persisting ADB serials or other device identifiers."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


CSV_FIELDS = [
    "package",
    "app_label",
    "app_label_source",
    "display_name",
    "display_name_source",
    "entry_type",
    "description",
    "description_source",
    "kind",
    "preinstalled",
    "origin",
    "brand_family",
    "debloat_scope",
    "enabled",
    "state",
    "risk",
    "selected",
]


def write_reports(inventory: dict, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    timestamp, number = stamp, 1
    while any((output_dir / f"inventory_{timestamp}.{ext}").exists() for ext in ("json", "csv")):
        number += 1  # deux exports dans la même seconde ne doivent pas s'écraser
        timestamp = f"{stamp}-{number}"

    json_path = output_dir / f"inventory_{timestamp}.json"
    csv_path = output_dir / f"inventory_{timestamp}.csv"

    safe_inventory = {
        **inventory,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "device": dict(inventory["device"]),
    }

    for forbidden in ("serial", "serial_number", "imei", "id"):
        safe_inventory["device"].pop(forbidden, None)

    json_path.write_text(
        json.dumps(safe_inventory, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=CSV_FIELDS,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(inventory["packages"])

    return json_path, csv_path
