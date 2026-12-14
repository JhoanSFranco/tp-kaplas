"""Shared settings for the resilience version of the hospital.

Two vhosts (two separate buildings on the same broker):
  /hospital   patients: triage platform, waiting rooms, quarantine
  /telemetry  ambulance vital signs: perishable data, audit buffer

Two transports, chosen with the environment variable HOSPITAL_TRANSPORT:
  plain (default, Phases A and B)  AMQP on localhost:5673, everybody logs in as admin/admin
  mtls  (Phase C)                  AMQPS on localhost:5671, each program shows ITS OWN
                                   client certificate; the broker logs it in as the
                                   certificate's Common Name (EXTERNAL mechanism)

The scripts never change: they only say WHO they are (identity) and WHICH
building they enter (vhost). This module decides how they get in.
"""
import os
import ssl
from pathlib import Path

import pika

HOST = "localhost"
TRANSPORT = os.environ.get("HOSPITAL_TRANSPORT", "plain")
PLAIN_PORT = 5673
TLS_PORT = 5671
CERTS_DIR = Path(__file__).resolve().parent.parent / "certs"

VHOST_HOSPITAL = "/hospital"
VHOST_TELEMETRY = "/telemetry"

# /hospital
TRIAGE_EXCHANGE = "hospital.triage"          # the sorting platform (direct)
QUARANTINE_EXCHANGE = "hospital.quarantine"  # DLX for poisoned marbles (fanout)
# /telemetry
TELEMETRY_EXCHANGE = "telemetry.in"          # where the ambulance monitors publish
AUDIT_EXCHANGE = "telemetry.audit"           # DLX for stale telemetry (direct)

MAX_PRIORITY = 10  # x-max-priority of the patient rooms (0 = lowest, 10 = highest)


def connect(vhost, identity="hospital-admin", cert_name=None):
    """Open a connection to one vhost as one identity.

    identity   who the program is: in mTLS mode, the CN of its certificate.
    cert_name  file name of the certificate to present (default: identity).
               Used by the security tests to present a forged certificate.
    """
    if TRANSPORT == "plain":
        params = pika.ConnectionParameters(
            host=HOST, port=PLAIN_PORT, virtual_host=vhost,
            credentials=pika.PlainCredentials("admin", "admin"),
        )
    elif TRANSPORT == "mtls":
        params = pika.ConnectionParameters(
            host=HOST, port=TLS_PORT, virtual_host=vhost,
            ssl_options=pika.SSLOptions(tls_context(cert_name or identity), server_hostname=HOST),
            # No password: the broker reads the user name from the certificate CN.
            credentials=pika.credentials.ExternalCredentials(),
        )
    else:
        raise SystemExit(f"Unknown HOSPITAL_TRANSPORT '{TRANSPORT}' (plain | mtls)")
    return pika.BlockingConnection(params)


def tls_context(cert_name):
    """Client side of mutual TLS.

    1) Trust only the Hospital Internal CA (not the public Internet CAs), and
       check that the broker's certificate is valid for 'localhost'.
    2) Present our own certificate + private key so the broker can check us.
    """
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(CERTS_DIR / "ca.crt"))
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=str(CERTS_DIR / f"{cert_name}.crt"), keyfile=str(CERTS_DIR / f"{cert_name}.key"))
    return context


def check_exchange_exists(channel, exchange):
    """Passive declare: checks the platform exists, never creates it (as in Mission 1)."""
    try:
        channel.exchange_declare(exchange=exchange, passive=True)
    except pika.exceptions.ChannelClosedByBroker as err:
        raise SystemExit(f"Exchange '{exchange}' not available ({err.reply_code} {err.reply_text}). "
                         f"Run setup_topology.py first.")
