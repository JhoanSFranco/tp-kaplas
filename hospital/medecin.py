"""Playmobil doctor: a worker that treats patients from one waiting room.

Physical model -> RabbitMQ
  Playmobil doctor            -> this consumer process
  "one marble in the hands"   -> basic_qos(prefetch_count=1)
  doctor holds the marble     -> message delivered but not yet acknowledged (Unacked)
  doctor puts the marble down -> basic_ack(delivery_tag) after the examination
  black marble down the trapdoor -> basic_reject(delivery_tag, requeue=False)
                                  -> the room's DLX sends it to room.quarantine
  doctor's tally sheet (Mission 5) -> Prometheus metrics on http://<host>:81xx/metrics

Unlike the producers, a worker must know the queue it consumes from: it sits
at the end of one corridor. Queue names still come from setup_topology.py.

Usage:
  python medecin.py                          -> Dr-A treats room.standard, 5 s per patient
  python medecin.py room.emergency Dr-B 3    -> Dr-B treats room.emergency, 3 s per patient
"""
import json
import sys
import time
from datetime import datetime

import pika
from prometheus_client import Counter, Gauge, Histogram, disable_created_metrics, start_http_server

from hospital_common import connect
from setup_topology import WAITING_ROOMS

DEFAULT_ROOM = "room.standard"
DEFAULT_DOCTOR = "Dr-A"
DEFAULT_EXAM_SECONDS = 5.0  # visible delay so the Unacked count can be observed

# ---------------------------------------------------------------------------
# Mission 5: the doctor's tally sheet (Prometheus metrics).
#
# Pull model: this process only keeps the CURRENT totals in memory and shows
# them on an HTTP page (/metrics). Prometheus comes to read that page every
# few seconds and stores the history. Nothing is pushed, nothing is logged.
#
# Only what the broker cannot know is measured here. Patients waiting
# (ready), patients in doctors' hands (unacked) and doctors present
# (consumers) come from RabbitMQ's own plugin, not from Python.
#
# Labels: 'queue' uses the RabbitMQ queue name (room.standard) so PromQL can
# join these series with the broker's ones; 'doctor' is the name given on the
# command line. Never a patient id: every label value is a new time series.
# ---------------------------------------------------------------------------
METRICS_PORTS = range(8101, 8109)  # 8 badge slots, the same list as prometheus/prometheus.yml

# Without this, every Counter/Histogram child also exports a '<name>_created'
# timestamp series that we never use: one useless series per metric child.
disable_created_metrics()

# Counter: only goes up (resets to 0 if the doctor restarts). Read it with
# rate()/increase(), never as a raw number. The library adds '_total'.
PATIENTS_TREATED = Counter(
    "hospital_patients_treated",
    "Patients examined successfully: counted only AFTER basic_ack, never at delivery.",
    ["queue", "doctor"],
)
PATIENTS_REJECTED = Counter(
    "hospital_patients_rejected",
    "Poisoned patients rejected with requeue=False (the room's DLX sends them to quarantine).",
    ["queue", "doctor"],
)
# Histogram: each treatment duration falls into cumulative buckets (le="5" counts
# every treatment <= 5 s), plus a _sum and a _count. Buckets surround the
# configured exam times (3 s, 5 s) and the dashboard thresholds (8 s, 15 s).
TREATMENT_SECONDS = Histogram(
    "hospital_treatment_duration_seconds",
    "Time from pickup to basic_ack, successful treatments only.",
    ["queue", "doctor"],
    buckets=(0.5, 1, 2, 3, 4, 5, 6, 8, 10, 15, 30, 60),
)
# Gauge: a level that goes up AND down. 1 while this doctor holds a patient.
# The broker's 'unacked' says how many patients a ROOM has in hands; this one
# says WHICH doctor is busy.
DOCTOR_BUSY = Gauge(
    "hospital_doctor_busy",
    "1 while this doctor holds a delivered, not yet acked/rejected patient, else 0.",
    ["queue", "doctor"],
)


def start_metrics_endpoint():
    """Open the doctor's /metrics page on the first free port 8101-8108.

    start_http_server() runs a small HTTP server in a daemon thread. It only
    reads the metric values; it never touches the pika channel, which stays
    in the main thread (pika's BlockingConnection is not thread-safe).
    """
    for port in METRICS_PORTS:
        try:
            start_http_server(port)
            return port
        except OSError:  # port already used by another doctor
            continue
    return None  # monitoring must never stop the treatment: the doctor still works


def now():
    return datetime.now().strftime("%H:%M:%S")


def main():
    room = sys.argv[1] if len(sys.argv) >= 2 else DEFAULT_ROOM
    doctor = sys.argv[2] if len(sys.argv) >= 3 else DEFAULT_DOCTOR
    exam_seconds = float(sys.argv[3]) if len(sys.argv) >= 4 else DEFAULT_EXAM_SECONDS

    if room not in WAITING_ROOMS:
        raise SystemExit(f"Unknown room '{room}'. Known rooms: {', '.join(WAITING_ROOMS)}")

    connection = connect()
    channel = connection.channel()

    # Passive declare: the corridor must already exist (created by setup_topology.py).
    try:
        channel.queue_declare(queue=room, passive=True)
    except pika.exceptions.ChannelClosedByBroker:
        raise SystemExit(f"Queue '{room}' not found. Run setup_topology.py first.")

    # 1) Before consuming: the doctor has two hands for a single marble.
    #    The broker will not push a second message to this consumer while one
    #    delivery is still unacknowledged. It must be set BEFORE basic_consume,
    #    otherwise the broker may already have pushed several patients.
    channel.basic_qos(prefetch_count=1)

    # Mission 5: one child series per (room, doctor), created now so that each
    # one is exported at 0 before the first patient. A series that appears
    # directly at 1 has no "before" value, and rate() would miss that first event.
    treated = PATIENTS_TREATED.labels(queue=room, doctor=doctor)
    rejected = PATIENTS_REJECTED.labels(queue=room, doctor=doctor)
    treatment_seconds = TREATMENT_SECONDS.labels(queue=room, doctor=doctor)
    busy = DOCTOR_BUSY.labels(queue=room, doctor=doctor)
    busy.set(0)
    metrics_port = start_metrics_endpoint()

    def treat_patient(ch, method, properties, body):
        # Mission 5: delivered != treated. From here until ack/reject the
        # patient is only "in the doctor's hands" (Unacked on the broker).
        busy.set(1)
        picked_up = time.perf_counter()  # monotonic clock, made for durations

        # Mission 4: reading and examining happen inside try. Any failure here
        # comes from the message itself (this worker has no database or network
        # call that could fail temporarily), so it is treated as permanent.
        try:
            patient = json.loads(body)  # black marble -> JSONDecodeError
            print(
                f"[{now()}] [{doctor}] picked up {patient['patient_id']} {patient['name']} "  # not a patient -> KeyError
                f"({patient['complaint']}, from {patient['source']}) "
                f"tag={method.delivery_tag} redelivered={method.redelivered}",
                flush=True,
            )
            time.sleep(exam_seconds)  # the medical examination
        except Exception as err:
            # 4) Black marble: push it through the trapdoor. requeue=False means
            #    "do NOT put it back in the room" (requeue=True would hand it back
            #    at once, forever). The broker removes it from the room and, as
            #    the room has a DLX, republishes it to room.quarantine.
            #    This frees the prefetch slot like an ack: the next patient comes.
            #    KeyboardInterrupt is not an Exception: CTRL+C still behaves as in
            #    Mission 3 (the unacked patient goes back to the room).
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            rejected.inc()  # Mission 5: counted once the reject is sent; no duration observed
            busy.set(0)
            print(
                f"[{now()}] [{doctor}] POISONED marble tag={method.delivery_tag} "
                f"redelivered={method.redelivered}: {type(err).__name__}: {err} | body={body[:60]!r} "
                f"-> rejected (requeue=False), sent to quarantine",
                flush=True,
            )
            return

        # 3) Only after the examination finished: put the marble down.
        #    The broker deletes the message and may deliver the next patient.
        #    The tag identifies this delivery on THIS channel, so the ack must
        #    be sent on the same channel that received it.
        ch.basic_ack(delivery_tag=method.delivery_tag)
        # Mission 5: only now is the patient "treated". observe() drops the
        # duration into its bucket and adds it to _sum and _count.
        treatment_seconds.observe(time.perf_counter() - picked_up)
        treated.inc()
        busy.set(0)
        print(f"[{now()}] [{doctor}] treated  {patient['patient_id']} -> ack sent, ready for next", flush=True)

    # 2) auto_ack=False: the broker keeps the patient "in the doctor's hands"
    #    (Unacked) until basic_ack arrives, instead of forgetting it at delivery.
    channel.basic_consume(queue=room, on_message_callback=treat_patient, auto_ack=False)

    print(f"[{now()}] [{doctor}] waiting in {room} (prefetch=1, {exam_seconds:g}s per patient). CTRL+C to stop.", flush=True)
    if metrics_port:
        print(f"[{now()}] [{doctor}] metrics on http://localhost:{metrics_port}/metrics", flush=True)
    else:
        print(f"[{now()}] [{doctor}] WARNING: ports 8101-8108 all taken, this doctor is NOT monitored.", flush=True)
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"[{now()}] [{doctor}] leaving; any unacked patient returns to {room}.")
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
