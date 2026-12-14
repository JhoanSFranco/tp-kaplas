# Simulated prompt / response pairs: Complementary Module (Phases A, B, C)

## Prompt A: The kinetic seesaw and the trapdoor timer

> In our Kapla hospital, strict FIFO is dangerous: a patient in hemorrhagic shock must not wait behind sprains. Physically, we added a kinetic seesaw before the doctor's arch: heavier marbles (more urgent) tip to the front, and marbles of the same weight stay in single file. Ambulance telemetry has its own chute with a trapdoor held by a 30-second sand timer; when it opens, the marble falls into an audit bin instead of reaching the doctor.
> 1. Explain how this seesaw and this trapdoor translate into RabbitMQ concepts.
> 2. Inspect our implementation in `resilience/hospital_resilience/` and explain how priority and expiration are configured and published.
> 3. Explain the RAM and CPU trade-offs of priority queues, and why a reading can still be stale even if the broker's timer did not expire.
> 4. Validate experimentally and document the results.

### Response

**1. Translation**

| Physical | RabbitMQ |
|---|---|
| Seesaw in the room | Priority queue: `queue_declare(..., arguments={"x-max-priority": 10})` |
| Weight of the marble | `pika.BasicProperties(priority=N)`, set by the triage table (shock 9, stroke 8, burns 7, ..., sprain 1) |
| Same weight = single file | FIFO is kept **inside** one priority level only |
| Sand timer on the chute | Per-queue TTL: `x-message-ttl: 30000` on `telemetry.vitals` |
| A shorter timer on one marble | Per-message TTL: `BasicProperties(expiration="5000")`, a string in ms. The shorter of the two wins |
| Trapdoor + audit bin | `x-dead-letter-exchange: telemetry.audit` + `x-dead-letter-routing-key: stale` → `audit.stale-telemetry` |

Expired messages do not vanish: the broker republishes them to the DLX with an `x-death` header (`reason: expired`, original queue, time).

**2. Implementation**
- `setup_topology.py` declares the rooms with `x-max-priority` and the quarantine DLX of Mission 4. It also declares the telemetry queue (in its own vhost `/telemetry`) with the TTL and its own direct DLX.
- `patients.py` computes the priority and publishes it with `delivery_mode=2`.
- `telemetry.py` publishes transient readings (`delivery_mode=1`: worthless after 30 s anyway), with an optional `expiration`.
- The doctor keeps `prefetch_count=1`. With a larger prefetch, low-priority patients would already sit in its buffer before the critical one arrives.

**3. Trade-offs and limits**
- The broker keeps one internal sub-queue per priority level, so each level costs memory and CPU on every enqueue/dequeue. 3 to 5 levels are usually enough.
- **Starvation:** under a constant flow of priority-9 patients, a priority-1 patient may wait forever. Mitigations: separate queues, or aging (raising the priority of patients who have waited too long).
- **The TTL only counts time spent in the queue.** A reading that travelled 40 s on a slow network before reaching the broker still looks fresh to it. The monitor (`monitor.py`) therefore also checks `measured_at` and rejects anything older than 30 s with `basic_reject(requeue=False)`, which goes to the same audit bin with `reason: rejected`.

**4. Results** (R2)
- Arrivals 4, 3, 5, **9**, 8 were treated 9, 8, 5, 4, 3.
- Telemetry not read within 30 s ended up in the audit queue with `expired`; the 5 s message expired first.
- A 40 s old reading was caught by the monitor and dropped with `rejected`.

---

## Prompt B: The ghost patient and the shared Post-it pad

> During our chaos test, a teammate picked up a marble the doctor had already treated and dropped it back on the ambulance ramp. The doctor, with no memory, treated it again: a duplicate medical act. Our remediation: numbered stickers on every marble and a shared Post-it pad where doctors write "in progress" and "done" before and after each treatment.
> 1. Explain why RabbitMQ cannot prevent this (at-least-once delivery) and what idempotence means for our doctors.
> 2. Explain `message_id` and `correlation_id`, and why a Python `set()` is not enough when several doctors share a room.
> 3. Reproduce the attack, then validate the remediation, including two doctors receiving the same copy at the same time.

### Response

**1. At-least-once**
- RabbitMQ deletes a message only after `basic_ack`. If the doctor treats the patient and the connection drops before the ack arrives, the broker redelivers the message (`redelivered=True`): **no loss, but a possible duplicate**.
- A replayed copy is byte-for-byte identical to a valid message, so the broker cannot tell them apart.
- **Idempotence:** treating the same event twice must have the same effect as treating it once. That responsibility moves from the broker to the consumer.

**2. Identifiers and shared state**
- `message_id` is the sticker: unique per patient **event**. Walk-ins use a random `uuid4`. Ambulances use a deterministic `uuid5` of the legacy text, so a radio retry or a replayed copy carries the same id.
- `correlation_id` is the medical case (`patient_id`). It links the admission to the ambulance telemetry of the same patient.
- A `set()` lives inside one process. Two doctors are two processes, so Dr-B never sees Dr-A's pad. The pad must be shared (Redis), and "check then write" must be a single atomic step: `SET dedup:<id> "in-progress:<doctor>" NX EX 30`. A `GET` followed by a `SET` would let two doctors both read "empty".
- Protocol in `medecin.py`:
  - **"done"** → ack without treatment (Discarded Duplicates bin).
  - **"in-progress"** → `basic_nack(requeue=True)` and retry later.
  - **After treatment** → write "done", then `basic_ack`.

**3. Results** (R3)
- **Attack without the pad:** 3 copies gave 3 medical acts.
- **Attack with the pad:** 1 act, 2 copies discarded.
- **Crash after treatment and before the ack:** 2 acts without the pad, 1 with it.
- **Race between two doctors:** 1 act; the second doctor saw "in-progress", retried, then saw "done".
- **Remaining limit:** a crash after the medical act but before writing "done". Closing it requires the act and the mark in the same database transaction (`UNIQUE(message_id)`).

---

## Prompt C: The Kapla vault and the sentry at the gate

> Anyone sitting around our Kapla table can see the colour and path of every marble, and could reach in to swap labels. We covered the corridors with an interlocking Kapla roof and placed a sentry Playmobil at the tunnel entrance who only lets in marbles carrying a badge stamped by the hospital. The patient building and the telemetry station are now separate buildings.
> 1. Explain how the roof, the sentry and the badges map to TLS, mTLS and client certificates in RabbitMQ.
> 2. Explain vhosts and `set_permissions` regexes, and which minimum rights each program needs.
> 3. Test the attacks (no certificate, forged certificate, wrong building, reading or writing where not allowed) and document the results.

### Response

**1. Roof, sentry, badges**
- **Roof = TLS (AMQPS, port 5671):** `listeners.ssl.default = 5671`, with `ssl_options.cacertfile / certfile / keyfile`. The cleartext listener is closed: `listeners.tcp = none`.
- **Hospital stamp = internal CA.** **Badges** = one X.509 client certificate per program.
- **Sentry = mutual TLS:** `ssl_options.verify = verify_peer` + `fail_if_no_peer_cert = true`. The broker checks the client, not only the reverse.
- **The badge is the login:** plugin `rabbitmq_auth_mechanism_ssl`, `auth_mechanisms.1 = EXTERNAL`, `ssl_cert_login_from = common_name`. Users have no password.
- **Python side:** `ssl.create_default_context(cafile=ca.crt)` + `load_cert_chain(cert, key)` → `pika.ConnectionParameters(port=5671, ssl_options=pika.SSLOptions(context, "localhost"), credentials=ExternalCredentials())`.

**2. Buildings and doors**
- vhosts `/hospital` and `/telemetry` are isolated namespaces: a user without permissions on a vhost cannot even connect to it.
- `set_permissions -p <vhost> <user> <configure> <write> <read>` takes three regexes; `^$` means no right.

| User (CN) | vhost | configure | write | read |
|---|---|---|---|---|
| `reception`, `ambulance` | `/hospital` | `^$` | `^hospital\.triage$` | `^$` |
| `doctor` | `/hospital` | `^$` | `^$` | `^room\.(standard\|emergency)$` |
| `telemetry-device` | `/telemetry` | `^$` | `^telemetry\.in$` | `^$` |
| `monitor` | `/telemetry` | `^$` | `^$` | `^telemetry\.vitals$` |
| `hospital-admin` | both | `.*` | `.*` | `.*` |

**3. Results** (R4)
- **First run:** false positives. The CA lacked `keyUsage`, so Python's strict verification rejected every connection. Fixed by adding the extensions to the CA, and by making the test require the expected refusal reason.
- **Second run:** 12/12, each refusal for the expected reason:
  - No certificate → `CERTIFICATE_REQUIRED`.
  - Forged certificate → `UNKNOWN_CA`.
  - Wrong vhost → `NOT_ALLOWED`.
  - Reception reading `room.emergency`, writing into the quarantine, or a doctor publishing → `ACCESS_REFUSED`.
- Phases A and B still work over mTLS: connections show `user=doctor ssl=True tlsv1.3 auth=EXTERNAL`.
- **Limit:** mTLS authenticates the program, not each message. A stolen genuine certificate can still replay messages, so Phase B's deduplication is still needed.
