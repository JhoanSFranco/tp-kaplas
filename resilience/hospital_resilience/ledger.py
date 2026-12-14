"""Reads the medical ledger (the hospital database) and the Post-it pad.

Usage:
  python ledger.py          list medical acts, flag duplicates
  python ledger.py --reset  empty the ledger and the pad (before an experiment)
"""
import sys
from collections import Counter

import redis

pad = redis.Redis(host="localhost", port=6379, decode_responses=True)

if "--reset" in sys.argv:
    keys = pad.keys("dedup:*")
    pad.delete("hospital:ledger", *keys)
    print(f"[ledger] reset: ledger emptied, {len(keys)} pad lines erased")
    sys.exit()

acts = pad.lrange("hospital:ledger", 0, -1)
counts = Counter(act.split("|")[0] for act in acts)
print(f"[ledger] {len(acts)} medical acts recorded")
for act in acts:
    message_id, patient_id, name, doctor = act.split("|")
    flag = "  <-- DUPLICATE MEDICAL ACT" if counts[message_id] > 1 else ""
    print(f"  {patient_id} {name:<14} by {doctor:<5} message_id={message_id[:8]}{flag}")
duplicates = {m: c for m, c in counts.items() if c > 1}
print(f"[ledger] duplicated events: {len(duplicates)}" + (f" {duplicates}" if duplicates else ""))
for key in sorted(pad.keys("dedup:*")):
    print(f"  pad {key[6:14]}... = {pad.get(key)}")
