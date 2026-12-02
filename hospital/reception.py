"""Left ramp (gentle slope): standard patient arrivals.

The producer knows only the platform (exchange) and the patient's label
(routing key). It never names a queue.

Usage:
  python reception.py                       -> sends 3 sample patients
  python reception.py "Alice" "sprained ankle"  -> sends one patient
"""
import json
import sys
import uuid
from datetime import datetime, timezone

import pika

from hospital_common import EXCHANGE, check_platform_exists, connect

SAMPLE_PATIENTS = [
    ("Alice Martin", "sprained ankle"),
    ("Bruno Petit", "mild fever"),
    ("Chloe Bernard", "small cut on the hand"),
]


def build_patient(name, complaint):
    """Common hospital JSON format (same fields as the ambulance adapter output)."""
    return {
        "patient_id": uuid.uuid4().hex[:8],
        "name": name,
        "complaint": complaint,
        "severity": "standard",
        "source": "reception",
        "arrival_time": datetime.now(timezone.utc).isoformat(),
    }


def main():
    patients = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else SAMPLE_PATIENTS

    connection = connect()
    channel = connection.channel()
    check_platform_exists(channel)
    # Publisher confirms: the broker now answers every publish (ack / nack / returned).
    channel.confirm_delivery()

    for name, complaint in patients:
        patient = build_patient(name, complaint)
        # Drop the marble on the platform: exchange + routing key, no queue name.
        # mandatory=True: if no corridor matches, the broker returns the marble
        # instead of letting it roll off the table silently.
        try:
            channel.basic_publish(
                exchange=EXCHANGE,
                routing_key=patient["severity"],  # 'standard'
                body=json.dumps(patient),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,  # Persistent patient in a durable waiting room.
                ),
                mandatory=True,
            )
            print(f"[reception] sent {patient['patient_id']} {name} -> key '{patient['severity']}'")
        except pika.exceptions.UnroutableError:
            print(f"[reception] UNROUTABLE {patient['patient_id']} {name}: no waiting room for key '{patient['severity']}'")

    connection.close()


if __name__ == "__main__":
    main()
