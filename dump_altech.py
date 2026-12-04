"""Save the state of every Altech thermostat and control box (read-only).

Usage (from the salus-it600-client folder, with the client installed):

    python dump_altech.py --host GATEWAY_IP --euid GATEWAY_EUID --out before.json

Nothing is written to the gateway. For each ALTHRSQ800 thermostat and ALTHRCU800
control box endpoint, only the mode-related blocks are saved; PINLockCode is removed.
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

    snapshot = {}
    for item in items:
        data = item.get("data", {})
        unique_id = data.get("UniID")
        if not (_model(item).upper().startswith("ALTH") or unique_id in box_ids):
            continue
        blocks = {
            block: {k: v for k, v in item[block].items() if k not in REDACTED}
            for block in BLOCKS
            if isinstance(item.get(block), dict)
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
