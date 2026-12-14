"""Right ramp (steep slope): ambulances, routing key 'emergency'.

Legacy ambulance format (unchanged from Mission 1):
    "<ambulance_id>|<LASTNAME FIRSTNAME>|<COMPLAINT>|<HHMM>"

Phase B: the sticker number is DETERMINISTIC. uuid5 of the legacy text gives
the same message_id every time the same transmission is sent: a radio retry
or a replayed copy is recognisable as the same patient event.

Usage:
  python ambulance.py                                         -> 2 sample ambulances
  python ambulance.py "AMB-07|DURAND PAUL|STROKE|1512" [...]  -> the given transmissions
"""
import sys
import uuid
from datetime import datetime, timezone

from common import TRIAGE_EXCHANGE, VHOST_HOSPITAL, check_exchange_exists, connect
from patients import build_patient, publish_patient

SAMPLE_LEGACY_MESSAGES = ["AMB-42|DUPONT JEAN|CARDIAC ARREST|1432", "AMB-17|LEROY MARIE|SEVERE BURNS|1440"]
# Fixed namespace for the hospital's deterministic ids (any constant UUID works).
HOSPITAL_NAMESPACE = uuid.UUID("6f1c9a52-4b0e-4d4c-9a57-2a3f1d0c8e11")


def event_id(legacy_message):
    return str(uuid.uuid5(HOSPITAL_NAMESPACE, legacy_message))


def post_it_adapter(legacy_message):
    """Adapter (Mission 1): legacy ambulance text -> common hospital JSON."""
    ambulance_id, full_name, complaint, hhmm = legacy_message.split("|")
    last_name, first_name = full_name.split(" ", 1)
    arrival = datetime.now(timezone.utc).replace(hour=int(hhmm[:2]), minute=int(hhmm[2:]), second=0, microsecond=0)
    return build_patient(
        patient_id=event_id(legacy_message)[:8],   # same transmission -> same patient id
        name=f"{first_name.title()} {last_name.title()}",
        complaint=complaint.lower(),
        severity="emergency",
        source=f"ambulance:{ambulance_id}",
        arrival_time=arrival.isoformat(),
    )


def main():
    legacy_messages = sys.argv[1:] or SAMPLE_LEGACY_MESSAGES
    connection = connect(VHOST_HOSPITAL, identity="ambulance")
    channel = connection.channel()
    check_exchange_exists(channel, TRIAGE_EXCHANGE)
    channel.confirm_delivery()
    for legacy in legacy_messages:
        publish_patient(channel, post_it_adapter(legacy), message_id=event_id(legacy), tag="ambulance")
    connection.close()


if __name__ == "__main__":
    main()
