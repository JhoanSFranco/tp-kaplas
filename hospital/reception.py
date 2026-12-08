"""Left ramp (gentle slope): standard patient arrivals.

The producer knows only the platform (exchange) and the patient's label
(routing key). It never names a queue.

Usage:
  python reception.py                       -> sends 3 sample patients
  python reception.py "Alice" "sprained ankle"  -> sends one patient
  python reception.py --every 2             -> Mission 5: one sample patient every 2 s
                                               until CTRL+C, metrics on :8001/metrics
"""
import itertools
import json
import sys
import uuid
from datetime import datetime, timezone

import pika
from prometheus_client import Counter, disable_created_metrics, start_http_server

from hospital_common import EXCHANGE, check_platform_exists, connect

# Mission 5: the reception's tally sheet. Only the continuous mode opens the
# /metrics page: a one-shot run lives less than a second, so Prometheus
# (which pulls every 5 s) would almost never see it.
METRICS_PORT = 8001  # scraped by the 'hospital-producers' job in prometheus/prometheus.yml
disable_created_metrics()
# published != delivered != treated: this only says what the BROKER answered
# to the publish (publisher confirms). Treatment is counted by the doctors.
PATIENTS_PUBLISHED = Counter(
    "hospital_patients_published",
    "Patients handed to the platform, by publisher-confirm outcome (confirmed | unroutable).",
    ["source", "severity", "outcome"],
)
for _outcome in ("confirmed", "unroutable"):  # export both at 0 from the start (see medecin.py)
    PATIENTS_PUBLISHED.labels(source="reception", severity="standard", outcome=_outcome)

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


def publish_patient(channel, patient):
    """Drop one patient on the platform (Missions 1-2 code, unchanged) and count the outcome."""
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
        # With confirm_delivery(), basic_publish returns only after the broker's ack.
        PATIENTS_PUBLISHED.labels(source="reception", severity=patient["severity"], outcome="confirmed").inc()
        print(f"[reception] sent {patient['patient_id']} {patient['name']} -> key '{patient['severity']}'", flush=True)
    except pika.exceptions.UnroutableError:
        PATIENTS_PUBLISHED.labels(source="reception", severity=patient["severity"], outcome="unroutable").inc()
        print(f"[reception] UNROUTABLE {patient['patient_id']} {patient['name']}: no waiting room for key '{patient['severity']}'", flush=True)


def main():
    continuous = len(sys.argv) >= 3 and sys.argv[1] == "--every"

    connection = connect()
    channel = connection.channel()
    check_platform_exists(channel)
    # Publisher confirms: the broker now answers every publish (ack / nack / returned).
    channel.confirm_delivery()

    if continuous:
        # Mission 5: a steady flow of patients, long enough to be scraped.
        every = float(sys.argv[2])
        start_http_server(METRICS_PORT)  # daemon thread; pika stays in this thread
        print(f"[reception] one patient every {every:g}s, metrics on http://localhost:{METRICS_PORT}/metrics. CTRL+C to stop.", flush=True)
        try:
            for name, complaint in itertools.cycle(SAMPLE_PATIENTS):
                publish_patient(channel, build_patient(name, complaint))
                # connection.sleep (not time.sleep) keeps pika serving heartbeats while waiting.
                connection.sleep(every)
        except KeyboardInterrupt:
            print("[reception] stopped.", flush=True)
    else:
        patients = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else SAMPLE_PATIENTS
        for name, complaint in patients:
            publish_patient(channel, build_patient(name, complaint))

    if connection.is_open:
        connection.close()


if __name__ == "__main__":
    main()
