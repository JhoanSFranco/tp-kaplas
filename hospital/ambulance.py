"""Right ramp (steep slope): ambulance arrivals.

The ambulance runs a legacy system that sends pipe-delimited text:
    "<ambulance_id>|<LASTNAME FIRSTNAME>|<COMPLAINT>|<HHMM>"

The folded Post-it (adapter) converts it into the common hospital JSON
before the marble reaches the platform.

Usage:
  python ambulance.py                                   -> sends 2 sample patients
  python ambulance.py "AMB-07|DURAND PAUL|STROKE|1512"  -> sends one patient
"""
import json
import sys
import uuid
from datetime import datetime, timezone

import pika

from hospital_common import EXCHANGE, check_platform_exists, connect

SAMPLE_LEGACY_MESSAGES = [
    "AMB-42|DUPONT JEAN|CARDIAC ARREST|1432",
    "AMB-17|LEROY MARIE|SEVERE BURNS|1440",
]


def post_it_adapter(legacy_message):
    """Adapter pattern: legacy ambulance text -> common hospital JSON (dict)."""
    ambulance_id, full_name, complaint, hhmm = legacy_message.split("|")
    last_name, first_name = full_name.split(" ", 1)
    today = datetime.now(timezone.utc)
    arrival = today.replace(hour=int(hhmm[:2]), minute=int(hhmm[2:]), second=0, microsecond=0)
    return {
        "patient_id": uuid.uuid4().hex[:8],
        "name": f"{first_name.title()} {last_name.title()}",
        "complaint": complaint.lower(),
        "severity": "emergency",          # every ambulance patient uses the emergency flow
        "source": f"ambulance:{ambulance_id}",
        "arrival_time": arrival.isoformat(),
    }


def main():
    legacy_messages = [sys.argv[1]] if len(sys.argv) >= 2 else SAMPLE_LEGACY_MESSAGES

    connection = connect()
    channel = connection.channel()
    check_platform_exists(channel)
    channel.confirm_delivery()  # publisher confirms (see reception.py)

    for legacy in legacy_messages:
        patient = post_it_adapter(legacy)
        try:
            channel.basic_publish(
                exchange=EXCHANGE,
                routing_key=patient["severity"],  # 'emergency'
                body=json.dumps(patient),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,  # Persistent patient in a durable waiting room.
                ),
                mandatory=True,  # unroutable patient -> error, not silent loss
            )
            print(f"[ambulance] '{legacy}' -> {patient['patient_id']} {patient['name']} -> key 'emergency'")
        except pika.exceptions.UnroutableError:
            print(f"[ambulance] UNROUTABLE {patient['patient_id']} {patient['name']}: no waiting room for key 'emergency'")

    connection.close()


if __name__ == "__main__":
    main()
