import json
import sys
from collections import Counter
from pathlib import Path

region = sys.argv[1] if len(sys.argv) > 1 else "malacca"
path = Path("data") / f"ais_{region}.jsonl"

per_vessel = Counter()
types = Counter()
total = 0

with path.open(encoding="utf-8") as f:
    for line in f:
        m = json.loads(line)
        total += 1
        types[m.get("MessageType", "?")] += 1
        per_vessel[m.get("MetaData", {}).get("MMSI")] += 1

print(f"Fichier : {path}")
print(f"Messages : {total} | navires distincts : {len(per_vessel)}")
print(f"Par type : {dict(types.most_common())}")
for k in (1, 3, 6):
    n = sum(1 for c in per_vessel.values() if c >= k)
    print(f"Navires avec au moins {k} positions : {n}")
print("Les 5 navires les plus bavards :", per_vessel.most_common(5))