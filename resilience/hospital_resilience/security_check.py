"""Phase C crash tests: try to get into the Kapla vault the wrong way.

Each test says what SHOULD happen. The script prints PASS when the broker
behaves as expected (attack refused / legitimate access accepted).

Run with the broker in mTLS mode:  HOSPITAL_TRANSPORT=mtls python security_check.py
"""
import json
import ssl
import warnings

import pika

from common import (CERTS_DIR, HOST, PLAIN_PORT, QUARANTINE_EXCHANGE, TLS_PORT, TRIAGE_EXCHANGE,
                    VHOST_HOSPITAL, VHOST_TELEMETRY, connect)

warnings.filterwarnings("ignore", category=DeprecationWarning)  # pika 1.5: BlockingConnection notice
results = []


def check(name, expect_ok, action, reasons=()):
    """Run one test. expect_ok=True: must succeed. False: must be refused,
    AND for one of the expected reasons: a refusal for another reason (e.g. the
    client rejecting the broker's certificate) proves nothing (validation run C1)."""
    try:
        detail = action() or "accepted"
        ok = True
    except Exception as err:  # every refusal (TCP, TLS, AMQP) is an exception
        detail = f"{type(err).__name__}: {str(err)[:140]}"
        ok = False
    right_reason = expect_ok or any(r.lower() in detail.lower() for r in reasons)
    verdict = "PASS" if ok == expect_ok and right_reason else "FAIL"
    results.append(verdict)
    print(f"[{verdict}] {name}\n        expected {'ACCEPT' if expect_ok else 'REFUSE'} -> {detail}")


def plain_connection():
    pika.BlockingConnection(pika.ConnectionParameters(
        host=HOST, port=PLAIN_PORT, virtual_host=VHOST_HOSPITAL,
        credentials=pika.PlainCredentials("admin", "admin"), connection_attempts=1, socket_timeout=3)).close()


def tls_without_client_cert():
    context = ssl.create_default_context(cafile=str(CERTS_DIR / "ca.crt"))  # trusts the broker, shows no card
    pika.BlockingConnection(pika.ConnectionParameters(
        host=HOST, port=TLS_PORT, virtual_host=VHOST_HOSPITAL, connection_attempts=1, socket_timeout=3,
        ssl_options=pika.SSLOptions(context, server_hostname=HOST),
        credentials=pika.credentials.ExternalCredentials())).close()


def publish(identity, vhost, exchange, routing_key, cert_name=None):
    def action():
        connection = connect(vhost, identity=identity, cert_name=cert_name)
        try:
            channel = connection.channel()
            channel.confirm_delivery()
            channel.basic_publish(exchange=exchange, routing_key=routing_key,
                                  body=json.dumps({"test": "security_check"}),
                                  properties=pika.BasicProperties(message_id="security-check"))
            return "published and confirmed"
        finally:
            if connection.is_open:
                connection.close()
    return action


def consume_one(identity, vhost, queue):
    def action():
        connection = connect(vhost, identity=identity)
        try:
            method, _, body = connection.channel().basic_get(queue=queue, auto_ack=False)
            return f"basic_get allowed (queue has {'a message' if method else 'nothing'}; not acked, it goes back)"
        finally:
            if connection.is_open:
                connection.close()
    return action


def enter(identity, vhost):
    def action():
        connect(vhost, identity=identity).close()
        return f"connected to {vhost} as {identity}"
    return action


print("=== 1. The doors ===")
check("T1 cleartext AMQP on 5673 (old door)", False, plain_connection, ["Transport indicated EOF", "refused"])
check("T2 TLS without a client certificate", False, tls_without_client_cert, ["CERTIFICATE_REQUIRED"])
check("T3 forged 'reception' card signed by a Rogue CA", False,
      lambda: connect(VHOST_HOSPITAL, "reception", cert_name="rogue-reception").close(), ["UNKNOWN_CA"])
check("T4 genuine 'reception' card enters /hospital", True, enter("reception", VHOST_HOSPITAL))

print("=== 2. Segmentation (vhosts) ===")
check("T5 'reception' tries to enter /telemetry", False, enter("reception", VHOST_TELEMETRY), ["NOT_ALLOWED - access to vhost"])
check("T6 'telemetry-device' tries to enter /hospital", False, enter("telemetry-device", VHOST_HOSPITAL), ["NOT_ALLOWED - access to vhost"])

print("=== 3. Least privilege inside /hospital (permission regexes) ===")
check("T7 'reception' publishes a patient on hospital.triage", True,
      publish("reception", VHOST_HOSPITAL, TRIAGE_EXCHANGE, "standard"))
check("T8 'reception' eavesdrops on room.emergency (read)", False, consume_one("reception", VHOST_HOSPITAL, "room.emergency"), ["ACCESS_REFUSED - read access"])
check("T9 'reception' injects into hospital.quarantine (tamper)", False,
      publish("reception", VHOST_HOSPITAL, QUARANTINE_EXCHANGE, ""), ["ACCESS_REFUSED - write access"])
check("T10 'doctor' publishes a fake patient on hospital.triage", False,
      publish("doctor", VHOST_HOSPITAL, TRIAGE_EXCHANGE, "emergency"), ["ACCESS_REFUSED - write access"])
check("T11 'doctor' reads room.standard (its job)", True, consume_one("doctor", VHOST_HOSPITAL, "room.standard"))
check("T12 'doctor' reads room.quarantine (not its job)", False, consume_one("doctor", VHOST_HOSPITAL, "room.quarantine"), ["ACCESS_REFUSED - read access"])

print(f"\n{results.count('PASS')}/{len(results)} PASS")
