"""Print only the schedule-related blocks of one Salus thermostat (read-only).

Usage (from the salus-it600-client folder, with the client installed):

    python dump_schedule.py --host GATEWAY_IP --euid GATEWAY_EUID --out snapshot.json

Nothing is written to the gateway. Only the blocks sTherS, sComm and sTimeH of
the thermostat "Cuisine" (001e5e0902ca5389) are saved: no Wi-Fi, cloud or
network information leaves your machine.
"""

from __future__ import annotations

import argparse
import asyncio
import json

from salus_it600.gateway import IT600Gateway

THERMOSTAT_ID = "001e5e0902ca5389"
BLOCKS = ("sTherS", "sComm", "sTimeH")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--euid", required=True)
    parser.add_argument("--id", default=THERMOSTAT_ID, help="thermostat UniID")
    parser.add_argument("--out", default="snapshot.json")
    args = parser.parse_args()

    async with IT600Gateway(host=args.host, euid=args.euid) as gateway:
        # connect() detects which encryption protocol the gateway uses.
        await gateway.connect()
        response = await gateway._make_encrypted_request(
            "read", {"requestAttr": "readall"}
        )

    snapshot = {}
    for item in response.get("id", []):
        data = item.get("data", {})
        if data.get("UniID", "").lower() != args.id.lower() or data.get("Endpoint") != 1:
            continue
        snapshot = {block: item[block] for block in BLOCKS if block in item}
        break

    if not snapshot:
        raise SystemExit(f"Thermostat {args.id} not found in the gateway response.")

    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(snapshot, handle, indent=2)
    print(f"Saved {args.out} ({', '.join(snapshot)})")
    print("ModeScheduleEnable =", snapshot.get("sTimeH", {}).get("ModeScheduleEnable"))


if __name__ == "__main__":
    asyncio.run(main())
