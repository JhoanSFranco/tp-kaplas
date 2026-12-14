"""Builds the resilient hospital: two buildings (vhosts) and their corridors.

/hospital (patients)
  hospital.triage (direct) --[standard]-->  room.standard   x-max-priority=10, DLX -> quarantine
                           --[emergency]--> room.emergency  x-max-priority=10, DLX -> quarantine
  hospital.quarantine (fanout) --> room.quarantine           (Mission 4, unchanged)

/telemetry (ambulance vital signs, Phase A)
  telemetry.in (direct) --[vitals]--> telemetry.vitals      x-message-ttl=30000 (the trapdoor timer)
                                                            DLX telemetry.audit, routing key 'stale'
  telemetry.audit (direct) --[stale]--> audit.stale-telemetry   (the audit bin under the trapdoor)

Physical model (Phase A)
  kinetic seesaw   -> x-max-priority: heavier (more urgent) marbles tip to the front
  trapdoor timer   -> x-message-ttl: after 30 s the floor opens and the marble falls
  bin under it     -> dead-letter exchange + audit queue (never lost, never treated as fresh)
"""
import base64
import json
import urllib.error
import urllib.request

import pika

from common import (AUDIT_EXCHANGE, MAX_PRIORITY, QUARANTINE_EXCHANGE, TELEMETRY_EXCHANGE,
                    TRIAGE_EXCHANGE, VHOST_HOSPITAL, VHOST_TELEMETRY, connect)

MANAGEMENT_API = "http://localhost:15673/api"

WAITING_ROOMS = {"room.standard": "standard", "room.emergency": "emergency"}
QUARANTINE_QUEUE = "room.quarantine"

TELEMETRY_QUEUE = "telemetry.vitals"
TELEMETRY_KEY = "vitals"
TELEMETRY_TTL_MS = 30_000
AUDIT_QUEUE = "audit.stale-telemetry"
AUDIT_KEY = "stale"


def management_put(path, body):
    request = urllib.request.Request(f"{MANAGEMENT_API}/{path}", method="PUT", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json"})
    request.add_header("Authorization", "Basic " + base64.b64encode(b"admin:admin").decode())
    urllib.request.urlopen(request).close()  # 201 created / 204 already exists


def create_vhost(vhost):
    """Vhosts are broker administration, not AMQP: use the Management HTTP API.

    A new vhost is an empty building that nobody may enter: the admin account
    (plain mode) gets full permissions on it explicitly. Per-program accounts
    with narrow permissions come in Phase C (scripts/setup_security.sh).
    """
    quoted = urllib.request.quote(vhost, safe="")
    management_put(f"vhosts/{quoted}", {})
    management_put(f"permissions/{quoted}/admin", {"configure": ".*", "write": ".*", "read": ".*"})
    print(f"[topology] vhost {vhost}")


def declare_queue(channel, queue, arguments):
    try:
        channel.queue_declare(queue=queue, durable=True, arguments=arguments)
    except pika.exceptions.ChannelClosedByBroker as err:
        raise SystemExit(f"[topology] {queue}: refused ({err.reply_code} {err.reply_text}). Queue arguments "
                         f"cannot be changed: delete the queue while EMPTY and run this again.") from None


def build_hospital():
    connection = connect(VHOST_HOSPITAL)
    channel = connection.channel()

    channel.exchange_declare(exchange=TRIAGE_EXCHANGE, exchange_type="direct", durable=True)
    channel.exchange_declare(exchange=QUARANTINE_EXCHANGE, exchange_type="fanout", durable=True)
    channel.queue_declare(queue=QUARANTINE_QUEUE, durable=True)
    channel.queue_bind(queue=QUARANTINE_QUEUE, exchange=QUARANTINE_EXCHANGE)
    print(f"[topology] {VHOST_HOSPITAL}: {QUARANTINE_EXCHANGE} (fanout) --> {QUARANTINE_QUEUE}")

    room_arguments = {
        # The seesaw. The broker keeps one internal sub-queue per priority level
        # and always serves the highest non-empty one. FIFO only inside a level.
        "x-max-priority": MAX_PRIORITY,
        "x-dead-letter-exchange": QUARANTINE_EXCHANGE,  # Mission 4 trapdoor (poisoned marbles)
    }
    for queue, routing_key in WAITING_ROOMS.items():
        declare_queue(channel, queue, room_arguments)
        channel.queue_bind(queue=queue, exchange=TRIAGE_EXCHANGE, routing_key=routing_key)
        print(f"[topology] {VHOST_HOSPITAL}: {TRIAGE_EXCHANGE} --[{routing_key}]--> {queue} "
              f"(x-max-priority={MAX_PRIORITY}, DLX {QUARANTINE_EXCHANGE})")
    connection.close()


def build_telemetry():
    connection = connect(VHOST_TELEMETRY)
    channel = connection.channel()

    # The audit bin is built BEFORE the trapdoor that drops marbles into it.
    channel.exchange_declare(exchange=AUDIT_EXCHANGE, exchange_type="direct", durable=True)
    channel.queue_declare(queue=AUDIT_QUEUE, durable=True)
    channel.queue_bind(queue=AUDIT_QUEUE, exchange=AUDIT_EXCHANGE, routing_key=AUDIT_KEY)

    channel.exchange_declare(exchange=TELEMETRY_EXCHANGE, exchange_type="direct", durable=True)
    declare_queue(channel, TELEMETRY_QUEUE, {
        "x-message-ttl": TELEMETRY_TTL_MS,           # the trapdoor timer (per-queue TTL)
        "x-dead-letter-exchange": AUDIT_EXCHANGE,    # where the trapdoor drops the marble
        "x-dead-letter-routing-key": AUDIT_KEY,      # the label it gets when it falls
    })
    channel.queue_bind(queue=TELEMETRY_QUEUE, exchange=TELEMETRY_EXCHANGE, routing_key=TELEMETRY_KEY)
    print(f"[topology] {VHOST_TELEMETRY}: {TELEMETRY_EXCHANGE} --[{TELEMETRY_KEY}]--> {TELEMETRY_QUEUE} "
          f"(TTL {TELEMETRY_TTL_MS} ms, DLX {AUDIT_EXCHANGE} key '{AUDIT_KEY}') --> {AUDIT_QUEUE}")
    connection.close()


def main():
    for vhost in (VHOST_HOSPITAL, VHOST_TELEMETRY):
        try:
            create_vhost(vhost)
        except urllib.error.URLError as err:
            raise SystemExit(f"[topology] Management API not reachable ({err}). Is the broker up?")
    build_hospital()
    build_telemetry()


if __name__ == "__main__":
    main()
