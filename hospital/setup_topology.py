"""Builds the hospital infrastructure: platform, corridors and the nurse's rules.

Physical model -> RabbitMQ
  sorting platform   -> exchange 'hospital.triage' (type direct)
  waiting corridors  -> queues 'room.standard' and 'room.emergency'
  nurse's rules      -> bindings (routing key -> queue)
  trapdoor next to each doctor -> queue argument 'x-dead-letter-exchange'
  quarantine chute   -> exchange 'hospital.quarantine' (type fanout)  = DLX
  quarantine box     -> queue 'room.quarantine'                       = DLQ

To add a waiting room, edit WAITING_ROOMS and run this script again.
The producers do not change.
"""
import pika

from hospital_common import EXCHANGE, connect

# queue name -> routing key (marble colour) the nurse sends to it
WAITING_ROOMS = {
    "room.standard": "standard",
    "room.emergency": "emergency",
}

# Mission 4: the quarantine for black marbles (toxic messages).
# Deliberately NOT in WAITING_ROOMS: it is not bound to the triage platform
# and no doctor treats it (medecin.py refuses it). Marbles wait there for
# inspection instead of being redelivered forever.
QUARANTINE_EXCHANGE = "hospital.quarantine"  # the DLX
QUARANTINE_QUEUE = "room.quarantine"         # the DLQ

# Every waiting room gets a trapdoor: a message rejected with requeue=False
# (or nacked with requeue=False) is removed from the room and republished by
# the broker to the DLX, with an 'x-death' header saying where it came from.
ROOM_ARGUMENTS = {"x-dead-letter-exchange": QUARANTINE_EXCHANGE}


def main():
    connection = connect()
    channel = connection.channel()

    # The platform. 'direct' = exact match between routing key and binding key.
    # durable=True: the platform definition survives a broker restart.
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

    # The quarantine is built BEFORE the rooms: if a room points to a DLX
    # that does not exist, its rejected marbles are silently dropped.
    # fanout: the routing key is ignored, so one box collects black marbles
    # from every room ('x-death' still records which room each came from).
    channel.exchange_declare(exchange=QUARANTINE_EXCHANGE, exchange_type="fanout", durable=True)
    # Durable box, no DLX of its own (no dead-letter loop), no length limit
    # (evidence is never dropped). Poisoned marbles keep delivery_mode=2.
    channel.queue_declare(queue=QUARANTINE_QUEUE, durable=True)
    channel.queue_bind(queue=QUARANTINE_QUEUE, exchange=QUARANTINE_EXCHANGE)
    print(f"[topology] {QUARANTINE_EXCHANGE} (fanout, DLX) --> {QUARANTINE_QUEUE} (DLQ)")

    for queue, routing_key in WAITING_ROOMS.items():
        # The corridor. Declaring is idempotent: same settings = no-op.
        # durable=True keeps the corridor after a restart and avoids the
        # transient non-exclusive queue restriction seen in validation run 1.
        # Both producers also mark patients persistent (delivery_mode=2).
        try:
            channel.queue_declare(queue=queue, durable=True, arguments=ROOM_ARGUMENTS)
        except pika.exceptions.ChannelClosedByBroker as err:
            # Queue arguments cannot be changed on an existing queue: a room
            # created before Mission 4 (without the trapdoor) is refused.
            raise SystemExit(
                f"[topology] {queue}: refused by the broker ({err.reply_code} {err.reply_text}).\n"
                f"  The room exists with other arguments. Delete it once, while EMPTY, then run this again:\n"
                f"  docker exec hospital-rabbitmq rabbitmqctl delete_queue {queue} --if-empty"
            ) from None
        # The nurse's rule: marbles labelled <routing_key> go into <queue>.
        channel.queue_bind(queue=queue, exchange=EXCHANGE, routing_key=routing_key)
        print(f"[topology] {EXCHANGE} --[{routing_key}]--> {queue} (dead letters -> {QUARANTINE_EXCHANGE})")

    connection.close()


if __name__ == "__main__":
    main()
