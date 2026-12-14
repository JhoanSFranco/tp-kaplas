"""Ambulance vital-signs monitor (Phase A): perishable telemetry in vhost /telemetry.

Telemetry is NOT a patient: it goes to its own building (vhost /telemetry),
its own exchange and its own queue, where a 30 s trapdoor timer
(x-message-ttl) drops stale readings into the audit bin.

correlation_id links each reading to the patient's admission: it is the
patient_id the Post-it adapter gives to the same ambulance transmission.

Usage:
  python telemetry.py                       3 fresh readings
  python telemetry.py --count 5             5 fresh readings
  python telemetry.py --age 40              readings measured 40 s ago (slow network)
  python telemetry.py --expiration-ms 5000  per-message TTL of 5 s (shorter than the queue's 30 s)
"""
import argparse
import json
import random
import uuid
from datetime import datetime, timedelta, timezone

import pika

from ambulance import event_id
from common import TELEMETRY_EXCHANGE, VHOST_TELEMETRY, check_exchange_exists, connect

PATIENT_EVENT = "AMB-42|DUPONT JEAN|CARDIAC ARREST|1432"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--age", type=float, default=0, help="seconds since the measurement was taken")
    parser.add_argument("--expiration-ms", type=int, default=None, help="per-message TTL")
    args = parser.parse_args()

    patient_id = event_id(PATIENT_EVENT)[:8]
    connection = connect(VHOST_TELEMETRY, identity="telemetry-device")
    channel = connection.channel()
    check_exchange_exists(channel, TELEMETRY_EXCHANGE)
    channel.confirm_delivery()

    for _ in range(args.count):
        measured_at = datetime.now(timezone.utc) - timedelta(seconds=args.age)
        reading = {
            "ambulance_id": "AMB-42",
            "patient_id": patient_id,
            "heart_rate": random.randint(110, 150),
            "spo2": random.randint(84, 93),
            "blood_pressure": f"{random.randint(70, 90)}/{random.randint(40, 55)}",
            "measured_at": measured_at.isoformat(),
        }
        channel.basic_publish(
            exchange=TELEMETRY_EXCHANGE,
            routing_key="vitals",
            body=json.dumps(reading),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=1,                  # transient: a reading is worthless after 30 s anyway
                message_id=str(uuid.uuid4()),
                correlation_id=patient_id,        # same medical case as the admission
                # Per-message TTL (string, in ms). The broker applies the SHORTER
                # of this value and the queue's x-message-ttl.
                expiration=str(args.expiration_ms) if args.expiration_ms else None,
            ),
            mandatory=True,
        )
        print(f"[telemetry] reading for {patient_id}: HR={reading['heart_rate']} SpO2={reading['spo2']} "
              f"measured_at={measured_at:%H:%M:%S} (age {args.age:g}s)"
              f"{f' expiration={args.expiration_ms}ms' if args.expiration_ms else ''}", flush=True)
    connection.close()


if __name__ == "__main__":
    main()
