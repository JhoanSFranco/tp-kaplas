"""Chaos tool (Phase B): the Ghost Patient Injection.

The attacker picks up a marble that was already treated and drops it back on
the intake ramp: the SAME body and the SAME sticker (message_id), because a
replayed message is a byte-for-byte copy of a valid one.

Usage:
  python replay.py                    the AMB-42 transmission, 3 identical copies
  python replay.py --copies 2 "AMB-07|DURAND PAUL|STROKE|1512"
"""
import argparse

from ambulance import SAMPLE_LEGACY_MESSAGES, event_id, post_it_adapter
from common import TRIAGE_EXCHANGE, VHOST_HOSPITAL, check_exchange_exists, connect
from patients import publish_patient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--copies", type=int, default=3)
    parser.add_argument("legacy", nargs="?", default=SAMPLE_LEGACY_MESSAGES[0])
    args = parser.parse_args()

    connection = connect(VHOST_HOSPITAL, identity="ambulance")
    channel = connection.channel()
    check_exchange_exists(channel, TRIAGE_EXCHANGE)
    channel.confirm_delivery()
    patient = post_it_adapter(args.legacy)
    for copy in range(1, args.copies + 1):
        publish_patient(channel, patient, message_id=event_id(args.legacy), tag=f"replay copy {copy}")
    connection.close()


if __name__ == "__main__":
    main()
