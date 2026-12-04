"""Save the state of every Altech thermostat and control box (read-only).

Usage (from the salus-it600-client folder, with the client installed):

    python dump_altech.py --host GATEWAY_IP --euid GATEWAY_EUID --out before.json

Nothing is written to the gateway. Thermostats (ALTHRSQ800): the mode-related blocks.
Control box (ALTHRCU800, every endpoint): every block, from readall and the deviceid
detail, to look for unknown fields such as the static pressure. PINLockCode is removed.
"""

from __future__ import annotations

import argparse
import asyncio
import json

from salus_it600.gateway import IT600Gateway

BLOCKS = ("sTherS", "sComm", "sTimeH", "sCtrBox", "sIntCtr")
REDACTED = {"PINLockCode"}


def _model(item: dict) -> str:
    for block in ("DeviceL", "sBasicS"):
        for key in ("ModelIdentifier_i", "ModelIdentifier"):
            value = item.get(block, {}).get(key)
            if isinstance(value, str):
                return value
    return ""


def _name(item: dict) -> str:
    raw = item.get("sZDO", {}).get("DeviceName")
    try:
        return json.loads(raw)["deviceName"]
    except (TypeError, ValueError, KeyError):
        return ""


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--euid", required=True)
    parser.add_argument("--out", default="altech.json")
    args = parser.parse_args()

    async with IT600Gateway(host=args.host, euid=args.euid) as gateway:
        await gateway.connect()
        response = await gateway._make_encrypted_request("read", {"requestAttr": "readall"})
        items = response.get("id", [])
        box_ids = {
            item.get("data", {}).get("UniID")
            for item in items
            if "sCtrBox" in item or _model(item).upper().startswith("ALTHRCU")
        }
        box_items = [i for i in items if i.get("data", {}).get("UniID") in box_ids]
        details = {}
        if box_items:
            detail = await gateway._make_encrypted_request(
                "read", {"requestAttr": "deviceid", "id": [{"data": i["data"]} for i in box_items]}
            )
            for item in detail.get("id", []):
                data = item.get("data", {})
                details[(data.get("UniID"), data.get("Endpoint"))] = item

    snapshot = {}
    for item in items:
        data = item.get("data", {})
        unique_id = data.get("UniID")
        if not (_model(item).upper().startswith("ALTH") or unique_id in box_ids):
            continue
        if unique_id in box_ids:
            # Control box: every block, the deviceid detail completing the readall summary.
            merged = {**item, **details.get((unique_id, data.get("Endpoint")), {})}
            wanted = [b for b in merged if b != "data"]
        else:
            merged, wanted = item, BLOCKS
        blocks = {
            block: (
                {k: v for k, v in merged[block].items() if k not in REDACTED}
                if isinstance(merged[block], dict)
                else merged[block]
            )
            for block in wanted
            if block in merged
        }
        if not blocks:
            continue
        key = f"{unique_id}/{data.get('Endpoint')}"
        snapshot[key] = {"name": _name(item), "model": _model(item), **blocks}

    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(snapshot, handle, indent=2, sort_keys=True)
    print(f"Saved {args.out}: {len(snapshot)} endpoints")
    for key, value in snapshot.items():
        mode = value.get("sTherS", {}).get("SystemMode")
        print(f"  {key} {value['name'] or value['model']}: SystemMode={mode}")


if __name__ == "__main__":
    asyncio.run(main())
