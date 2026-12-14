"""Left ramp (gentle slope): walk-in patients, routing key 'standard'.

Usage:
  python reception.py                              -> 3 sample patients
  python reception.py "Alice Martin" "mild fever"  -> one patient
"""
import sys
import uuid

from common import TRIAGE_EXCHANGE, VHOST_HOSPITAL, check_exchange_exists, connect
from patients import build_patient, publish_patient

SAMPLE_PATIENTS = [("Alice Martin", "sprained ankle"), ("Bruno Petit", "mild fever"),
                   ("Chloe Bernard", "small cut on the hand")]


def main():
    patients = [tuple(sys.argv[1:3])] if len(sys.argv) >= 3 else SAMPLE_PATIENTS
    connection = connect(VHOST_HOSPITAL, identity="reception")
    channel = connection.channel()
    check_exchange_exists(channel, TRIAGE_EXCHANGE)
    channel.confirm_delivery()
    for name, complaint in patients:
        # A walk-in admission is a new event every time: a random sticker number.
        patient = build_patient(uuid.uuid4().hex[:8], name, complaint, "standard", "reception")
        publish_patient(channel, patient, message_id=str(uuid.uuid4()), tag="reception")
    connection.close()


if __name__ == "__main__":
    main()
