"""Playmobil doctor, resilient version (Missions 3-4 + Phases A and B).

Kept from the main assignment: prefetch_count=1, manual basic_ack,
basic_reject(requeue=False) for poisoned marbles (-> room.quarantine).

Phase A: the room is a priority queue. With prefetch=1 the doctor holds one
marble at a time, so every time his hands are free the broker hands him the
HEAVIEST marble waiting (highest priority), not the oldest one.

Phase B: the Post-it pad (deduplication store) is shared by ALL doctors: a
Redis key per sticker number (message_id).
  SET dedup:<id> "in-progress:<doctor>" NX EX 30
      atomic "write my name only if the line is empty": exactly one doctor
      wins, even if two doctors pick up two copies at the same instant.
  after the treatment: SET dedup:<id> "done:<doctor>" EX 86400, THEN basic_ack.

  pad says "done"         -> duplicate: drop it in the Discarded Duplicates bin
                             (no treatment) and ack at once
  pad says "in-progress"  -> a colleague is treating the same event right now:
                             put the marble back (nack, requeue=True) and look
                             again later; if the colleague crashed, his line
                             expires after 30 s and the patient is treated once
  no sticker              -> cannot be checked: refused to quarantine

Every treatment is written in the medical ledger (Redis list hospital:ledger):
the "hospital database" where duplicate medical acts would show up.

Usage:
  python medecin.py room.emergency Dr-A 3                 normal doctor
  python medecin.py room.emergency Dr-A 3 --no-dedup      no Post-it pad (the vulnerability)
  python medecin.py room.emergency Dr-A 3 --crash-before-ack
        treats ONE patient, writes "done", then dies before basic_ack
        (the network hiccup of the module: processed, but never acknowledged)
"""
import json
import os
import sys
import time
from datetime import datetime

import pika
import redis

from common import VHOST_HOSPITAL, connect
from setup_topology import WAITING_ROOMS

LEASE_SECONDS = 30            # how long an "in-progress" line is valid
DONE_SECONDS = 24 * 3600      # how long a treated sticker is remembered
LEDGER = "hospital:ledger"


def now():
    return datetime.now().strftime("%H:%M:%S")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    room = args[0] if len(args) >= 1 else "room.standard"
    doctor = args[1] if len(args) >= 2 else "Dr-A"
    exam_seconds = float(args[2]) if len(args) >= 3 else 3.0
    dedup = "--no-dedup" not in flags
    crash_before_ack = "--crash-before-ack" in flags
    if room not in WAITING_ROOMS:
        raise SystemExit(f"Unknown room '{room}'. Known rooms: {', '.join(WAITING_ROOMS)}")

    pad = redis.Redis(host="localhost", port=6379, decode_responses=True)
    pad.ping()

    connection = connect(VHOST_HOSPITAL, identity="doctor")
    channel = connection.channel()
    channel.queue_declare(queue=room, passive=True)
    channel.basic_qos(prefetch_count=1)

    def log(msg):
        print(f"[{now()}] [{doctor}] {msg}", flush=True)

    def treat_patient(ch, method, properties, body):
        message_id = properties.message_id
        label = f"id={message_id[:8] if message_id else None} prio={properties.priority} redelivered={method.redelivered}"

        # --- Phase B: check the Post-it pad BEFORE touching the patient --------
        key = f"dedup:{message_id}"
        if dedup:
            if not message_id:
                ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
                log(f"NO STICKER {label}: cannot be deduplicated -> rejected to quarantine")
                return
            claimed = pad.set(key, f"in-progress:{doctor}", nx=True, ex=LEASE_SECONDS)
            if not claimed:
                state = pad.get(key) or "expired"
                if state.startswith(("done", "rejected")):
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    log(f"DUPLICATE {label}: pad says '{state}' -> Discarded Duplicates bin, ack, NOT treated")
                    return
                # in-progress by a colleague (or line expired between SET and GET)
                log(f"BUSY ELSEWHERE {label}: pad says '{state}' -> put back (nack requeue), retry later")
                time.sleep(1)
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                return

        # --- Missions 3-4: examine (a poisoned marble fails here) -------------
        try:
            patient = json.loads(body)
            log(f"picked up {patient['patient_id']} {patient['name']:<14} {patient['complaint']:<20} {label}")
            time.sleep(exam_seconds)
            # The medical act, recorded in the hospital database.
            pad.rpush(LEDGER, f"{message_id}|{patient['patient_id']}|{patient['name']}|{doctor}")
        except Exception as err:
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            if dedup:
                pad.set(key, f"rejected:{doctor}", ex=DONE_SECONDS)
            log(f"POISONED {label}: {type(err).__name__}: {err} -> rejected to quarantine")
            return

        if dedup:
            pad.set(key, f"done:{doctor}", ex=DONE_SECONDS)   # write the pad first...
        if crash_before_ack:
            log(f"treated {patient['patient_id']} ... CRASH before basic_ack (simulated network hiccup)")
            os._exit(1)                                     # ...die before the ack
        ch.basic_ack(delivery_tag=method.delivery_tag)
        log(f"treated  {patient['patient_id']} -> ack")

    channel.basic_consume(queue=room, on_message_callback=treat_patient, auto_ack=False)
    log(f"waiting in {room} (prefetch=1, {exam_seconds:g}s per patient, dedup={'ON' if dedup else 'OFF'}"
        f"{', crash-before-ack' if crash_before_ack else ''}). CTRL+C to stop.")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        log("leaving.")
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
