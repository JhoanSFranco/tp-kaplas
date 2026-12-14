# Complementary Module: Advanced Resilience (Kapla hospital)
#Anderson Adarve, Mateo Giraldo, Nicolas Grosso, Oziel Ferreira, Rafael Paz, Johan Franco, Joao Araujo

Missions 1 to 6 are in `../hospital`, `../README.md` and `../prompt_log.md`.
This module has its own broker, code and prompt log: [prompt_log_resilience.md](prompt_log_resilience.md) (entries R1 to R4).
Module statement: [complement_tp_resilience.md](complement_tp_resilience.md).

> The physical Kapla scenarios for Phases A, B and C are design proposals that still have to be built and photographed. All results below were **executed** on the broker (2026-12-14, RabbitMQ 4.4.1).

## Validation status

| Phase | Topic | Success criteria (module) | Status | Evidence |
|---|---|---|---|---|
| A | Vital priority and the ticking clock | `x-max-priority`, `BasicProperties(priority, expiration)`, RAM/CPU trade-offs, dead-lettering on expiry (`x-dead-letter-exchange` + `x-dead-letter-routing-key`) | **PASSED** | R2 |
| B | Replay attack and consumer idempotence | `BasicProperties(message_id, correlation_id)`, atomic lookup-and-set (Redis `SET NX`), race between concurrent doctors | **PASSED** | R3 |
| C | Eavesdropping and segregated enclaves | TLS listener (`ssl_options.*`, `verify_peer`), `ssl.SSLContext` + `pika.SSLOptions`, vhosts + `set_permissions` mapped to certificate CN | **PASSED** (run C2, after a failed run C1) | R4 |

Key results:
- **A**: arrivals 4, 3, 5, **9**, 8 were treated 9, 8, 5, 4, 3 (FIFO kept inside a level). Telemetry not read within 30 s → `audit.stale-telemetry` with `x-death=expired`. A reading already 40 s old was caught by the monitor (`x-death=rejected`).
- **B**: without the pad, 3 replayed copies gave **3 medical acts**; with the pad, **1**. A crash between treatment and `basic_ack` gave 2 acts without the pad and 1 with it. Two doctors racing for 2 simultaneous copies: 1 act.
- **C**: 12/12 security tests, each refused for the expected reason (`CERTIFICATE_REQUIRED`, `UNKNOWN_CA`, `NOT_ALLOWED` vhost, `ACCESS_REFUSED` read/write). Phases A and B still work over mTLS, with each program logged in as its certificate CN.

## Architecture

```mermaid
flowchart LR
    subgraph H["vhost /hospital"]
        R[reception.py<br/>CN=reception] -- "standard, priority, message_id" --> X{{hospital.triage<br/>direct}}
        A[ambulance.py + Post-it<br/>CN=ambulance] -- "emergency, priority, message_id" --> X
        X --> QS[["room.standard<br/>x-max-priority=10"]]
        X --> QE[["room.emergency<br/>x-max-priority=10"]]
        QS & QE -- "reject requeue=False" --> Q{{hospital.quarantine}} --> QQ[[room.quarantine]]
        QS & QE --> D(("medecin.py<br/>CN=doctor<br/>prefetch=1"))
        D <-- "SET NX dedup:message_id" --> P[(Redis<br/>Post-it pad + ledger)]
    end
    subgraph T["vhost /telemetry"]
        TD[telemetry.py<br/>CN=telemetry-device] --> TX{{telemetry.in}} --> TV[["telemetry.vitals<br/>x-message-ttl=30000"]]
        TV -- "expired / rejected<br/>key 'stale'" --> AX{{telemetry.audit}} --> AQ[[audit.stale-telemetry]]
        TV --> M(("monitor.py<br/>CN=monitor<br/>age check"))
    end
```
All AMQP traffic: TLS on 5671, mutual authentication with certificates signed by the Hospital Internal CA (Phase C).

## How to run

```bash
cd resilience
pip install -r requirements.txt            # pika, redis

# Phases A and B: plain mode (AMQP 5673, admin/admin), UI http://localhost:15673
docker compose up -d
cd hospital_resilience
python setup_topology.py                   # vhosts, priority rooms, telemetry TTL, audit
python ambulance.py "AMB-04|GARCIA INES|HEMORRHAGIC SHOCK|1504"
python medecin.py room.emergency Dr-A 1    # flags: --no-dedup  --crash-before-ack
python telemetry.py [--age 40] [--expiration-ms 5000];  python monitor.py
python replay.py --copies 3;  python ledger.py [--reset];  python peek.py hospital room.emergency

# Phase C: mTLS mode
cd ..
bash scripts/make_certs.sh                 # CA, server, one certificate per program, a forged one
bash scripts/setup_security.sh             # users = certificate CN, least-privilege permissions
RABBITMQ_CONF=rabbitmq.mtls.conf docker compose up -d
cd hospital_resilience
HOSPITAL_TRANSPORT=mtls python security_check.py      # 12 attack / access tests
HOSPITAL_TRANSPORT=mtls python medecin.py room.emergency Dr-A 1   # every script works the same way
```
`peek.py` takes the vhost **without** the leading slash (`hospital`, `telemetry`): Git Bash rewrites `/hospital` into a Windows path.

## Layout

```
docker-compose.yml           separate broker (5673 / 5671 / 15673) + Redis (6379)
rabbitmq/rabbitmq.plain.conf Phases A-B: cleartext, shared admin login
rabbitmq/rabbitmq.mtls.conf  Phase C: TLS only, verify_peer, EXTERNAL auth by certificate CN
rabbitmq/enabled_plugins     management, prometheus, auth_mechanism_ssl
scripts/make_certs.sh        Hospital Internal CA + certificates (certs/ is git-ignored)
scripts/setup_security.sh    users and set_permissions regexes
hospital_resilience/
  common.py                  connection: plain or mTLS, vhost names, exchange names
  setup_topology.py          vhosts, priority rooms, quarantine, telemetry TTL + audit DLX
  patients.py                triage priority table, message_id / correlation_id, publish
  reception.py, ambulance.py producers (ambulance: deterministic uuid5 message_id)
  medecin.py                 doctor: priority, Redis SET NX deduplication, ledger, chaos flags
  telemetry.py, monitor.py   perishable vital signs, 30 s validity, second age check
  replay.py                  attacker: re-injects identical copies
  ledger.py, peek.py         evidence: medical acts / queue content with x-death
  security_check.py          Phase C tests (refusal must have the expected reason)
prompt_log_resilience.md     prompts, design, real results (R1-R4)
```
