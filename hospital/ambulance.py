"""Right ramp (steep slope): ambulance arrivals.

The ambulance runs a legacy system that sends pipe-delimited text:
    "<ambulance_id>|<LASTNAME FIRSTNAME>|<COMPLAINT>|<HHMM>"

The folded Post-it (adapter) converts it into the common hospital JSON
before the marble reaches the platform.

Usage:
  python ambulance.py                                   -> sends 2 sample patients
  python ambulance.py "AMB-07|DURAND PAUL|STROKE|1512"  -> sends one patient
  python ambulance.py --every 5                         -> Mission 5: one sample ambulance every 5 s
                                                           until CTRL+C, metrics on :8002/metrics
"""
import itertools
import json
import sys
import uuid
from datetime import datetime, timezone

import pika
from prometheus_client import Counter, disable_created_metrics, start_http_server

from hospital_common import EXCHANGE, check_platform_exists, connect

# Mission 5: same tally sheet as reception.py (see the comments there).
# source='ambulance', not the ambulance id: one label value per vehicle would
# multiply the time series for no decision the Director needs.
METRICS_PORT = 8002  # scraped by the 'hospital-producers' job in prometheus/prometheus.yml
disable_created_metrics()
PATIENTS_PUBLISHED = Counter(
    "hospital_patients_published",
    "Patients handed to the platform, by publisher-confirm outcome (confirmed | unroutable).",
    ["source", "severity", "outcome"],
)
for _outcome in ("confirmed", "unroutable"):
    PATIENTS_PUBLISHED.labels(source="ambulance", severity="emergency", outcome=_outcome)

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


def publish_patient(channel, legacy):
    """Adapt one legacy message and drop it on the platform (Missions 1-2 code, unchanged)."""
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
        PATIENTS_PUBLISHED.labels(source="ambulance", severity=patient["severity"], outcome="confirmed").inc()
        print(f"[ambulance] '{legacy}' -> {patient['patient_id']} {patient['name']} -> key 'emergency'", flush=True)
    except pika.exceptions.UnroutableError:
        PATIENTS_PUBLISHED.labels(source="ambulance", severity=patient["severity"], outcome="unroutable").inc()
        print(f"[ambulance] UNROUTABLE {patient['patient_id']} {patient['name']}: no waiting room for key 'emergency'", flush=True)


def main():
    continuous = len(sys.argv) >= 3 and sys.argv[1] == "--every"

    connection = connect()
    channel = connection.channel()
    check_platform_exists(channel)
    channel.confirm_delivery()  # publisher confirms (see reception.py)

    if continuous:
        every = float(sys.argv[2])
        start_http_server(METRICS_PORT)
        print(f"[ambulance] one ambulance every {every:g}s, metrics on http://localhost:{METRICS_PORT}/metrics. CTRL+C to stop.", flush=True)
        try:
            for legacy in itertools.cycle(SAMPLE_LEGACY_MESSAGES):
                publish_patient(channel, legacy)
                connection.sleep(every)
        except KeyboardInterrupt:
            print("[ambulance] stopped.", flush=True)
    else:
        legacy_messages = [sys.argv[1]] if len(sys.argv) >= 2 else SAMPLE_LEGACY_MESSAGES
        for legacy in legacy_messages:
            publish_patient(channel, legacy)

    if connection.is_open:
        connection.close()


if __name__ == "__main__":
    main()
