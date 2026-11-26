import asyncio
import json
import os
import time
from collections import Counter
from datetime import datetime, timezone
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
BOXES = [[[s, w], [n, e]] for (w, s, e, n) in REGIONS.values()]

OUT_DIR = Path("data") / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

types = Counter()
total = 0


def out_file():
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return OUT_DIR / f"ais_{day}.jsonl"


async def listen():
    global total
    async with websockets.connect(URL, open_timeout=60) as ws:
        await ws.send(json.dumps({"APIKey": API_KEY, "BoundingBoxes": BOXES}))
        print("Connecté, collecte en cours (Ctrl+C pour arrêter)")
        last_report = time.monotonic()

        async for raw in ws:
            msg = json.loads(raw)
            if "error" in msg:
                raise RuntimeError(f"Erreur du serveur : {msg}")
            if msg.get("MessageType") == "SubscriptionConfirmation":
                continue

            with out_file().open("a", encoding="utf-8") as f:
                f.write(raw if isinstance(raw, str) else raw.decode())
                f.write("\n")

            total += 1
            types[msg.get("MessageType", "?")] += 1

            if time.monotonic() - last_report >= 60:
                print(f"{datetime.now():%H:%M:%S} | {total} messages | {dict(types)}")
                last_report = time.monotonic()


async def main():
    if not API_KEY:
        raise SystemExit("Clé introuvable : vérifiez le fichier .env")
    delay = 5
    while True:
        try:
            await listen()
        except (OSError, websockets.exceptions.WebSocketException, RuntimeError) as err:
            print(f"Coupure : {err}. Nouvelle tentative dans {delay} s...")
        await asyncio.sleep(delay)
        delay = min(delay * 2, 120)


try:
    asyncio.run(main())
except KeyboardInterrupt:
    print(f"\nArrêt. {total} messages collectés.")