"""Chaos tool (Mission 4): drops a black marble on the sorting platform.

A black marble is a toxic message: the doctor's code fails every time it
tries to read it. Two kinds are available:
  broken-json     -> the body is not valid JSON (json.loads raises)
  missing-fields  -> valid JSON, but not a patient (no 'patient_id', 'name', ...)

Like the ramps, this script knows only the platform (exchange) and the
label (routing key). It never names a queue, so it goes through the same
nurse's rules as a real patient.

Usage:
  python poison.py                            -> one broken-json marble, key 'standard'
  python poison.py emergency                  -> one broken-json marble, key 'emergency'
  python poison.py standard missing-fields    -> one missing-fields marble, key 'standard'
"""
import json
import sys

import pika

from hospital_common import EXCHANGE, check_platform_exists, connect

BLACK_MARBLES = {
    # Truncated JSON: json.loads raises JSONDecodeError.
    "broken-json": b'{"patient_id": "BLACK-01", "name": "Unknown", "complaint": ',
    # Parses, but the doctor needs patient['patient_id']: KeyError.
    "missing-fields": json.dumps({"hello": "world", "note": "not a patient"}).encode(),
}


def main():
    routing_key = sys.argv[1] if len(sys.argv) >= 2 else "standard"
    kind = sys.argv[2] if len(sys.argv) >= 3 else "broken-json"
    if kind not in BLACK_MARBLES:
        raise SystemExit(f"Unknown kind '{kind}'. Known kinds: {', '.join(BLACK_MARBLES)}")
    body = BLACK_MARBLES[kind]

    connection = connect()
    channel = connection.channel()
    check_platform_exists(channel)
    channel.confirm_delivery()  # same guarantees as the real ramps

    try:
        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=routing_key,
            body=body,
            properties=pika.BasicProperties(
                content_type="application/json",  # it claims to be JSON: that is the trap
                delivery_mode=2,
            ),
            mandatory=True,
        )
        print(f"[poison] black marble '{kind}' -> key '{routing_key}': {body[:50]!r}")
    except pika.exceptions.UnroutableError:
        print(f"[poison] UNROUTABLE: no waiting room for key '{routing_key}'")

    connection.close()


if __name__ == "__main__":
    main()
