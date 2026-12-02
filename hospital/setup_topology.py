"""Builds the hospital infrastructure: platform, corridors and the nurse's rules.

Physical model -> RabbitMQ
  sorting platform   -> exchange 'hospital.triage' (type direct)
  waiting corridors  -> queues 'room.standard' and 'room.emergency'
  nurse's rules      -> bindings (routing key -> queue)

To add a waiting room, edit WAITING_ROOMS and run this script again.
The producers do not change.
"""
from hospital_common import EXCHANGE, connect

# queue name -> routing key (marble colour) the nurse sends to it
WAITING_ROOMS = {
    "room.standard": "standard",
    "room.emergency": "emergency",
}


def main():
    connection = connect()
    channel = connection.channel()

    # The platform. 'direct' = exact match between routing key and binding key.
    # durable=True: the platform definition survives a broker restart.
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="direct", durable=True)

    for queue, routing_key in WAITING_ROOMS.items():
        # The corridor. Declaring is idempotent: same settings = no-op.
        # durable=True is required: RabbitMQ 4.x refuses transient non-exclusive
        # queues (validation run 1). Only the corridor survives a restart; the
        # patients inside are still transient until Mission 2 (delivery_mode=2).
        channel.queue_declare(queue=queue, durable=True)
        # The nurse's rule: marbles labelled <routing_key> go into <queue>.
        channel.queue_bind(queue=queue, exchange=EXCHANGE, routing_key=routing_key)
        print(f"[topology] {EXCHANGE} --[{routing_key}]--> {queue}")

    connection.close()


if __name__ == "__main__":
    main()
