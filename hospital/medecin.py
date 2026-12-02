"""Playmobil doctor: a worker that treats patients from one waiting room.

Physical model -> RabbitMQ
  Playmobil doctor            -> this consumer process
  "one marble in the hands"   -> basic_qos(prefetch_count=1)
  doctor holds the marble     -> message delivered but not yet acknowledged (Unacked)
  doctor puts the marble down -> basic_ack(delivery_tag) after the examination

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

from hospital_common import connect
from setup_topology import WAITING_ROOMS

DEFAULT_ROOM = "room.standard"
DEFAULT_DOCTOR = "Dr-A"
DEFAULT_EXAM_SECONDS = 5.0  # visible delay so the Unacked count can be observed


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

    def treat_patient(ch, method, properties, body):
        patient = json.loads(body)
        print(
            f"[{now()}] [{doctor}] picked up {patient['patient_id']} {patient['name']} "
            f"({patient['complaint']}, from {patient['source']}) "
            f"tag={method.delivery_tag} redelivered={method.redelivered}",
            flush=True,
        )
        time.sleep(exam_seconds)  # the medical examination

        # 3) Only after the examination finished: put the marble down.
        #    The broker deletes the message and may deliver the next patient.
        #    The tag identifies this delivery on THIS channel, so the ack must
        #    be sent on the same channel that received it.
        ch.basic_ack(delivery_tag=method.delivery_tag)
        print(f"[{now()}] [{doctor}] treated  {patient['patient_id']} -> ack sent, ready for next", flush=True)

    # 2) auto_ack=False: the broker keeps the patient "in the doctor's hands"
    #    (Unacked) until basic_ack arrives, instead of forgetting it at delivery.
    channel.basic_consume(queue=room, on_message_callback=treat_patient, auto_ack=False)

    print(f"[{now()}] [{doctor}] waiting in {room} (prefetch=1, {exam_seconds:g}s per patient). CTRL+C to stop.", flush=True)
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"[{now()}] [{doctor}] leaving; any unacked patient returns to {room}.")
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
