"""Common patient format, triage priority and publishing (used by every ramp).

Phase A: the triage nurse gives each marble a WEIGHT (AMQP priority 0-10).
Phase B: each marble carries a numbered sticker (AMQP message_id) and the
         number of its medical case (AMQP correlation_id).
"""
import json
from datetime import datetime, timezone

import pika

from common import TRIAGE_EXCHANGE

# The seesaw weights. Values outside this table fall back to the default of
# the flow. 9 = "skip ahead of everyone", 1 = "can wait" (as in the module).
TRIAGE_PRIORITY = {
    "hemorrhagic shock": 9,
    "cardiac arrest": 9,
    "stroke": 8,
    "severe burns": 7,
    "open fracture": 5,
    "fracture": 4,
    "deep cut": 3,
    "mild fever": 2,
    "sprained ankle": 1,
    "small cut on the hand": 1,
}
DEFAULT_PRIORITY = {"standard": 1, "emergency": 5}


def triage_priority(complaint, severity):
    return TRIAGE_PRIORITY.get(complaint.lower(), DEFAULT_PRIORITY[severity])


def build_patient(patient_id, name, complaint, severity, source, arrival_time=None):
    return {
        "patient_id": patient_id,
        "name": name,
        "complaint": complaint,
        "severity": severity,
        "priority": triage_priority(complaint, severity),
        "source": source,
        "arrival_time": arrival_time or datetime.now(timezone.utc).isoformat(),
    }


def publish_patient(channel, patient, message_id, tag):
    """Drop one marble on the triage platform. Returns True if the broker confirmed it.

    priority       -> where the marble lands on the seesaw (x-max-priority room)
    message_id     -> the sticker: unique per patient EVENT, used by the doctors'
                      deduplication pad (Phase B). A copy of the event keeps it.
    correlation_id -> the medical case: links this admission with the
                      ambulance telemetry of the same patient.
    """
    try:
        channel.basic_publish(
            exchange=TRIAGE_EXCHANGE,
            routing_key=patient["severity"],
            body=json.dumps(patient),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,                 # persistent (Mission 2)
                priority=patient["priority"],    # Phase A
                message_id=message_id,           # Phase B
                correlation_id=patient["patient_id"],
            ),
            mandatory=True,                      # unroutable -> error (Mission 1)
        )
    except pika.exceptions.UnroutableError:
        print(f"[{tag}] UNROUTABLE {patient['patient_id']}: no waiting room for key '{patient['severity']}'", flush=True)
        return False
    print(f"[{tag}] sent {patient['patient_id']} {patient['name']:<14} {patient['complaint']:<22} "
          f"key={patient['severity']:<9} priority={patient['priority']} message_id={message_id}", flush=True)
    return True
