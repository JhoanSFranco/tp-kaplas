"""Clinical monitor (Phase A): consumes ambulance telemetry, never acts on stale data.

The broker's TTL only measures time spent WAITING IN THE QUEUE. A reading can
also be old because it travelled slowly before reaching the broker. So the
monitor checks the reading's own clock (measured_at) as a second guard:
older than 30 s -> basic_reject(requeue=False) -> the queue's DLX sends it to
audit.stale-telemetry (x-death reason 'rejected'; broker expiry gives 'expired').

Usage: python monitor.py [seconds per reading]
"""
import json
import sys
import time
from datetime import datetime, timezone

from common import VHOST_TELEMETRY, connect
from setup_topology import TELEMETRY_QUEUE, TELEMETRY_TTL_MS

VALIDITY_SECONDS = TELEMETRY_TTL_MS / 1000


def main():
    work_seconds = float(sys.argv[1]) if len(sys.argv) >= 2 else 0.5
    connection = connect(VHOST_TELEMETRY, identity="monitor")
    channel = connection.channel()
    channel.queue_declare(queue=TELEMETRY_QUEUE, passive=True)
    channel.basic_qos(prefetch_count=1)

    def on_reading(ch, method, properties, body):
        reading = json.loads(body)
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(reading["measured_at"])).total_seconds()
        if age > VALIDITY_SECONDS:
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            print(f"[monitor] STALE   case={properties.correlation_id} age={age:5.1f}s > {VALIDITY_SECONDS:g}s "
                  f"-> rejected to audit, NOT used", flush=True)
            return
        time.sleep(work_seconds)
        ch.basic_ack(delivery_tag=method.delivery_tag)
        print(f"[monitor] FRESH   case={properties.correlation_id} age={age:5.1f}s HR={reading['heart_rate']} "
              f"SpO2={reading['spo2']} -> used for the clinical decision", flush=True)

    channel.basic_consume(queue=TELEMETRY_QUEUE, on_message_callback=on_reading, auto_ack=False)
    print(f"[monitor] watching {TELEMETRY_QUEUE} (validity {VALIDITY_SECONDS:g}s). CTRL+C to stop.", flush=True)
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        pass
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
