import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

REGIONS = {
    "hormuz": (47.7, 22.0, 60.5, 30.55),
    "suez": (32.0, 21.0, 37.0, 33.0),
    "malacca": (95.0, 0.9, 104.75, 6.0),
}


def region_of(lat, lon):
    for name, (w, s, e, n) in REGIONS.items():
        if w <= lon <= e and s <= lat <= n:
            return name
    return "autre"


types, by_region, by_hour = Counter(), Counter(), Counter()
windows = defaultdict(int)  # (mmsi, fenêtre de 10 min) -> nombre de positions
win_region = {}
total = bad = 0

for path in sorted(Path("data/raw").glob("ais_*.jsonl")):
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                m = json.loads(line)
            except json.JSONDecodeError:
                bad += 1  # la dernière ligne peut être incomplète
                continue
            total += 1
            mtype = m.get("MessageType", "?")
            types[mtype] += 1
            body = m.get("Message", {}).get(mtype, {})
            if "Latitude" not in body:
                continue
            meta = m.get("MetaData", {})
            try:
                ts = datetime.strptime(meta["time_utc"][:19], "%Y-%m-%d %H:%M:%S")
            except (KeyError, ValueError):
                continue
            reg = region_of(body["Latitude"], body["Longitude"])
            win = ts.replace(minute=ts.minute // 10 * 10, second=0)
            key = (meta.get("MMSI"), win)
            windows[key] += 1
            win_region[key] = reg
            by_region[reg] += 1
            by_hour[ts.strftime("%H h UTC")] += 1

print(f"Messages : {total} (lignes illisibles : {bad})")
print(f"Par type : {dict(types.most_common())}")
print(f"Positions par région : {dict(by_region)}")
print("Positions par heure :", dict(sorted(by_hour.items())))

print(f"\nFenêtres navire x 10 min : {len(windows)}")
for reg in list(REGIONS) + ["autre"]:
    counts = [c for k, c in windows.items() if win_region[k] == reg]
    if not counts:
        continue
    pct = lambda k: 100 * sum(1 for c in counts if c >= k) / len(counts)
    print(f"  {reg:<8} {len(counts):>6} fenêtres | >=2 positions : {pct(2):.0f}% "
          f"| >=3 : {pct(3):.0f}% | >=5 : {pct(5):.0f}%")