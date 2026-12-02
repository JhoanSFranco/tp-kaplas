"""Shared settings for every hospital process.

Only the name of the sorting platform (the exchange) lives here.
Queue names are deliberately NOT here: producers must never know them.
They live in setup_topology.py.
"""
import pika

RABBITMQ_HOST = "localhost"
EXCHANGE = "hospital.triage"  # the central sorting platform


def connect():
    """Open a blocking TCP connection to the broker (the Kapla structure)."""
    return pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))


def check_platform_exists(channel):
    """Passive declare: only checks that the exchange exists, never creates it.

    If setup_topology.py has not been run, the broker answers 404 NOT_FOUND
    and closes the channel. We turn that into a clear message.
    """
    try:
        channel.exchange_declare(exchange=EXCHANGE, passive=True)
    except pika.exceptions.ChannelClosedByBroker:
        raise SystemExit(f"Exchange '{EXCHANGE}' not found. Run setup_topology.py first.")
