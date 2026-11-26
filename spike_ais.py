import asyncio
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

import websockets
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("AISSTREAM_API_KEY")
URL = "wss://stream.aisstream.io/v0/stream"

# (ouest, sud, est, nord), repris de la page Regions
REGIONS = {
    "hormuz": (47.7, 22.0, 60.5, 30.55),
    "suez": (32.0, 21.0, 37.0, 33.0),
    "malacca": (95.0, 0.9, 104.75, 6.0),
}

region = sys.argv[1] if len(sys.argv) > 1 else "hormuz"
duration = int(sys.argv[2]) if len(sys.argv) > 2 else 120  # secondes

if region not in REGIONS:
    raise SystemExit(f"Région inconnue. Choix : {', '.join(REGIONS)}")

w, s, e, n = REGIONS[region]
BOX = [[[s, w], [n, e]]]  # AISStream attend [latitude, longitude]


async def main():
    if not API_KEY:
        raise SystemExit("Clé introuvable : vérifiez le fichier .env")

    Path("data").mkdir(exist_ok=True)
    out_path = Path("data") / f"ais_{region}.jsonl"

    print(f"Région : {region} | durée : {duration} s | fichier : {out_path}")
    types = Counter()
    vessels = set()
    total = 0

    async with websockets.connect(URL, open_timeout=60) as ws:
        await ws.send(json.dumps({"APIKey": API_KEY, "BoundingBoxes": BOX}))
        start = time.monotonic()
        last_report = start

        with out_path.open("a", encoding="utf-8") as f:
            while time.monotonic() - start < duration:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=15)
                except asyncio.TimeoutError:
                    print("  ... silence depuis 15 s")
                    continue

                msg = json.loads(raw)
                if "error" in msg:
                    raise SystemExit(f"Erreur du serveur : {msg}")
                if msg.get("MessageType") == "SubscriptionConfirmation":
                    continue

                f.write(raw if isinstance(raw, str) else raw.decode())
                f.write("\n")

                total += 1
                types[msg.get("MessageType", "?")] += 1
                mmsi = msg.get("MetaData", {}).get("MMSI")
                if mmsi:
                    vessels.add(mmsi)

                now = time.monotonic()
                if now - last_report >= 15:
                    el = now - start
                    print(f"  {el:>4.0f} s | {total} messages | "
                          f"{total / el * 60:.0f}/min | {len(vessels)} navires")
                    last_report = now

    el = time.monotonic() - start
    print(f"\nTotal : {total} messages en {el:.0f} s, soit {total / el * 60:.0f} par minute")
    print(f"Navires distincts : {len(vessels)}")
    print(f"Par type : {dict(types.most_common())}")


try:
    asyncio.run(main())
except TimeoutError:
    print("\nLe serveur n'a pas terminé la connexion à temps. Réessayez plus tard.")
except websockets.exceptions.ConnectionClosed as err:
    print(f"\nConnexion fermée par le serveur : {err}")