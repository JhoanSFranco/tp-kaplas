# Kapla Hospital: RabbitMQ asynchronous architecture

AUTHORS: 
  Anderson ADARVE VALENCIA \
  João ARAÚJO COSTA \
  Jhoan FRANCO RUIZ \
  Rafael PAZ FERNANDES \
  Nicolás GROSSO SAN ROMAN \
  Oziel FERREIRA DA SILVA \
  Mateo GIRALDO ARBOLEDA

Practical assignment *Architecture of Distributed Systems: RabbitMQ, From Physics to Code*.
The physical Kapla hospital (ramps, sorting platform, corridors, Playmobil doctors, Post-it adapter)
is translated into RabbitMQ and Python (`pika`), one Phase 6 mission at a time.

This README explains how to run the project and how each mission was validated so far.
The full reasoning, exact prompts and raw outputs are in [prompt_log.md](prompt_log.md) (entries cited below).
The architecture of each mission is drawn in [evolution-architecture-diagrams.md](evolution-architecture-diagrams.md).

## Validation status

| Mission | Topic | Success criteria (assignment) | Status | Evidence |
|---|---|---|---|---|
| 1 | Decoupling (the triage nurse) | Direct exchange, routing key, binding | **PASSED** (run 2, after a failed run 1) | Entries 5, 6 |
| 2 | Fault tolerance (the reinforced ark) | `durable=True`, `delivery_mode=2` | **PASSED** | Entries 7, 8 |
| 3 | Load balancing (the Playmobil bottleneck) | `basic_qos(prefetch_count=1)`, `basic_ack` | **PASSED** | Entry 9 |
| 4 | Chaos engineering (the poisoned marble) | DLX, DLQ, `basic_reject(requeue=False)` / `basic_nack` | **PASSED** | Entry 10 (design); results below |
| 5 | Observability (the Director's control room) | `prometheus_client` (Counter, Gauge, Histogram), `/metrics`, `rabbitmq_prometheus`, PromQL `rate()` / `histogram_quantile()`, Grafana dashboard | **PASSED** (pipeline, dashboard queries and dashboard screenshot) | Entries 12 (design), 13 |

## From the Kapla table to the code

| Physical hospital | RabbitMQ / Python | Where |
|---|---|---|
| Gentle ramp (standard patients) | Producer, routing key `standard` | [hospital/reception.py](hospital/reception.py) |
| Steep ramp (ambulances) | Producer, routing key `emergency` | [hospital/ambulance.py](hospital/ambulance.py) |
| Folded Post-it in the 90° turn | `post_it_adapter()`: legacy `AMB-42\|DUPONT JEAN\|CARDIAC ARREST\|1432` → common JSON | [hospital/ambulance.py](hospital/ambulance.py) |
| Sorting platform | Exchange `hospital.triage` (type `direct`, durable) | [hospital/setup_topology.py](hospital/setup_topology.py) |
| The nurse's rules | Bindings `standard → room.standard`, `emergency → room.emergency` | [hospital/setup_topology.py](hospital/setup_topology.py) |
| Waiting corridors | Durable queues `room.standard`, `room.emergency` | [hospital/setup_topology.py](hospital/setup_topology.py) |
| Reinforced rooms that keep their patients | Durable topology + persistent messages (`delivery_mode=2`) | setup + both producers |
| Playmobil doctor, one marble in the hands | Worker with `prefetch_count=1`, `auto_ack=False`, `basic_ack` | [hospital/medecin.py](hospital/medecin.py) |
| Trapdoor next to each doctor | Room argument `x-dead-letter-exchange` + `basic_reject(requeue=False)` | setup + [hospital/medecin.py](hospital/medecin.py) |
| Quarantine chute and box | DLX `hospital.quarantine` (fanout) → DLQ `room.quarantine` | [hospital/setup_topology.py](hospital/setup_topology.py) |
| Black marble | Toxic message (corrupted JSON, missing fields) | [hospital/poison.py](hospital/poison.py) (chaos tool) |
| Each doctor's / ramp's tally sheet | `prometheus_client` metrics on an HTTP `/metrics` page | [hospital/medecin.py](hospital/medecin.py), producers (`--every` mode) |
| The building's own sensors | `rabbitmq_prometheus` plugin, port 15692 | RabbitMQ image |
| The clerk who walks round and copies every sheet every 5 s | Prometheus (pull-based scrape) | [prometheus/prometheus.yml](prometheus/prometheus.yml) |
| The Director's screen upstairs | Grafana dashboard | [grafana/dashboards/hospital-director.json](grafana/dashboards/hospital-director.json) |

The producers never name a queue. They only know the exchange and the routing key ([hospital/hospital_common.py](hospital/hospital_common.py)).

## Setup

Requirements: Docker, Python 3.10+.

```bash
# 1. Broker (RabbitMQ 4 + Management UI). Prometheus/Grafana are not needed for Missions 1 to 4.
docker compose up -d rabbitmq
#    Management UI: http://localhost:15672  (guest / guest)
#    Mission 5: docker compose up -d   (adds Prometheus :9090 and Grafana :3000, admin / admin)

# 2. Python environment
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\activate
pip install -r hospital/requirements.txt

# 3. All scripts are run from the hospital/ folder
cd hospital
```

Useful command to watch the queues during every test (from a second terminal):

```bash
docker exec hospital-rabbitmq rabbitmqctl -q list_queues name durable messages_ready messages_unacknowledged consumers
```

> **Rooms with other arguments.** RabbitMQ refuses to redeclare a queue whose arguments differ
> (`PRECONDITION_FAILED`). This happens, for example, with rooms created before Mission 4, which have no DLX.
> `setup_topology.py` then stops and prints the fix: delete that room once, while it is empty
> (`rabbitmqctl delete_queue <room> --if-empty`), and run the script again.
> Last resort: recreate the broker container and its storage (this **deletes all queued messages**):
> `docker compose rm -s -f -v rabbitmq && docker compose up -d rabbitmq`.

---

## Mission 1: Decoupling (the triage nurse)

**Goal.** The ramps drop patients on the platform without knowing the corridors. The nurse reads the label and pushes each patient into the right corridor.

**Implementation.**
- `setup_topology.py` declares the `direct` exchange `hospital.triage`, both queues and both bindings.
- The producers publish to the exchange with a routing key only, plus `mandatory=True` and publisher confirms (`confirm_delivery()`). An unroutable patient therefore raises an error instead of being lost silently.
- The ambulance's legacy text is converted to the common JSON by the Post-it adapter before publishing.

**How to reproduce.**

```bash
python reception.py        # before the topology exists -> "Exchange 'hospital.triage' not found. Run setup_topology.py first."
python setup_topology.py
python reception.py        # 3 standard patients
python ambulance.py        # 2 ambulance patients, through the Post-it adapter
docker exec hospital-rabbitmq rabbitmqctl -q list_bindings source_name routing_key destination_name
```

Read the payloads without removing them: in the Management UI, open **Queues → room.emergency → Get messages** and pick the Ack mode **Nack message requeue true**. The same request with curl:

```bash
curl -s -u guest:guest -H 'content-type: application/json' \
  -d '{"count":5,"ackmode":"ack_requeue_true","encoding":"auto"}' \
  http://localhost:15672/api/queues/%2F/room.emergency/get
```

**Expected.** `room.standard` = 3 Ready, `room.emergency` = 2 Ready. The emergency payloads look like
`{"name": "Jean Dupont", "complaint": "cardiac arrest", "severity": "emergency", "source": "ambulance:AMB-42", ...}`.

**Recorded results (2026-12-02, RabbitMQ 4.4.1).**

| Run | Outcome |
|---|---|
| Run 1 (Entry 5) | **FAILED.** Queues declared with `durable=False` are refused by RabbitMQ 4.x (`transient_nonexcl_queues` is denied). Without confirms, the producers still printed "sent", and all 5 patients were dropped silently. |
| Fix (Entry 6) | Durable exchange and queues. Producers now use `confirm_delivery()` and `mandatory=True`. |
| Detection test (Entry 6) | With the exchange present but no queues, all 3 standard patients reported `UNROUTABLE`, so the loss became visible. |
| Run 2 (Entry 6) | **PASSED.** Bindings `standard → room.standard`, `emergency → room.emergency`. Queues 3 / 2 Ready, in arrival order. Ambulance payloads adapted to JSON (`"source": "ambulance:AMB-42"`, `"ambulance:AMB-17"`). |

**Screenshots for the report:** Exchanges → `hospital.triage` (type direct, D, bindings table); Queues tab (3 / 2 Ready); Get messages on both queues.

---

## Mission 2: Fault tolerance (the reinforced ark)

**Goal.** Waiting patients survive an abrupt crash and restart of the broker, without being published again.

**Implementation.**
- **Corridors survive:** the exchange and both queues are declared `durable=True`.
- **Patients survive:** both producers publish with `delivery_mode=2` (persistent).
- **Publication is confirmed:** publisher confirms ensure the broker accepted each patient before the crash.

**How to reproduce** (on the compose broker; restart the *same* container, do not use `docker compose down`, which would discard its storage):

```bash
python reception.py && python ambulance.py           # 3 standard + 2 emergency, all confirmed
docker exec hospital-rabbitmq rabbitmqctl -q list_queues name messages_ready
docker kill --signal=KILL hospital-rabbitmq          # abrupt power-off (exit code 137)
docker start hospital-rabbitmq
docker exec hospital-rabbitmq rabbitmqctl await_startup   # repeat if the node is not registered yet
docker exec hospital-rabbitmq rabbitmqctl -q list_queues name messages_ready   # BEFORE running any script
```

Then compare the payloads with Get messages (requeue mode): same `patient_id`s, same JSON, `delivery_mode: 2`.

**Recorded results (2026-12-02, RabbitMQ 4.4.1, dedicated test broker on port 5673; Entries 7 and 8).**

| Experiment | `room.standard` before → after | `room.emergency` before → after |
|---|---:|---:|
| Baseline: durable queues, transient messages | 3 → 0 | 2 → 0 |
| Persistent messages (`delivery_mode=2`) | **3 → 3** | **2 → 2** |

- **Survivors:** all 5 patients came back with identical IDs and payloads: standard `e81e714f`, `3a45cd69`, `0e236782`; emergency `2399ce7c`, `8150767c`.
- **The test was clean:** no producer or setup script ran after the restart (`SIGKILL`, exit 137, same container and volume).
- **Scope:** this demonstrates **persistence**, not high availability. A single node is unavailable while it is down, and disk loss is not covered.

**Screenshots for the report:** Queues tab after restart (3 / 2 Ready, 0 Unacked); Get messages showing the original IDs and `delivery_mode: 2`.

---

## Mission 3: Load balancing (the Playmobil bottleneck)

**Goal.** A doctor holds one patient at a time and receives the next one only after finishing the current one.

**Implementation** ([hospital/medecin.py](hospital/medecin.py)):
- `channel.basic_qos(prefetch_count=1)`, **before** `basic_consume`: at most one unacknowledged patient per doctor.
- `basic_consume(..., auto_ack=False)`: the broker keeps the patient as *Unacked* until the doctor confirms.
- `ch.basic_ack(delivery_tag=method.delivery_tag)`, as the **last** step of the callback, after the exam.

```bash
python medecin.py [room] [doctor] [exam_seconds]     # defaults: room.standard Dr-A 5
```

**How to reproduce.**

```bash
# A: one doctor, a burst of 6 patients
python medecin.py room.standard Dr-A 5               # terminal 1
python reception.py && python reception.py           # terminal 2
docker exec hospital-rabbitmq rabbitmqctl -q list_consumers queue_name ack_required prefetch_count

# B (control): the same doctor without basic_qos, then kill it before it finishes
sed '/channel.basic_qos/d' medecin.py > medecin_noqos.py
python medecin_noqos.py room.standard Dr-NoQoS 5     # terminal 1, then publish 6 patients and kill -9 it
rm medecin_noqos.py

# C: two doctors share one room, an emergency doctor in the other room, one doctor crashes
python medecin.py room.standard Dr-A 5
python medecin.py room.standard Dr-B 5
python medecin.py room.emergency Dr-E 3
python reception.py && python ambulance.py           # then kill -9 Dr-B during an exam
```

**Recorded results (2026-12-02, RabbitMQ 4.4.1; Entry 9).**

| Experiment | Consumers (prefetch) | Max Unacked per doctor | Observation |
|---|---|---:|---|
| A: one doctor, 6 patients | 1 (prefetch 1) | **1** | Queue went Ready 5 / Unacked 1 → 0 / 0. Each `picked up` came in the same second as the previous `ack sent`, every 5 s. |
| B: control, no QoS | 1 (prefetch 0 = unlimited) | **6** | All 6 patients pushed to one doctor at once. After `kill -9`, the 5 unacked patients returned to Ready. |
| C: two doctors + crash | 2 standard + 1 emergency (prefetch 1) | **1** | Workload shared, Unacked = 2 = 2 doctors × 1. Dr-B killed mid-exam: Ready 2 → 3, and Dr-A treated that patient with `redelivered=True`. All 17 patients treated, queues 0 / 0. |

Broker view of the consumers: `ack_required true`, `prefetch_count 1`. Producers were not changed.

**Screenshots for the report** (use a long exam, e.g. `python medecin.py room.standard Dr-A 15`, so the UI has time to refresh):
- **Queues tab:** Ready 5 / Unacked 1.
- **Queue page → Consumers:** Prefetch count 1, Ack required.
- **After `kill -9` of a doctor:** Consumers −1 and Ready +1.

**Known limits (Entry 9):**
- **At-least-once delivery:** a doctor that crashes after the exam but before the ack causes the patient to be examined twice.
- **Poison messages:** a message that always fails was redelivered forever. Mission 4 fixes this.

---

## Mission 4: Chaos engineering (the poisoned marble)

**Goal.** A black marble (a message that makes the doctor's code fail every time) is removed from its room after its **first** failure. It goes to a quarantine box instead of being redelivered forever, and the valid patients behind it keep being treated.

**The problem (measured on the Mission 3 code, before the change).** `medecin.py` called `json.loads(body)` without `try/except`:
1. The black marble raised `JSONDecodeError`, and the doctor process crashed (exit code 1).
2. The marble had not been acked, so the broker put it back **at the head** of `room.standard` with `redelivered=True`.
3. The doctor was started 3 times and crashed all 3 times, without treating anyone.
4. "Valid Two", behind the marble, was never treated. The room was paralysed.

**Concepts.**
- **Dead Letter Exchange (DLX):** an ordinary exchange that a queue names in its `x-dead-letter-exchange` argument.
  - When a message "dies" in that queue, the broker removes it and republishes it to the DLX. It dies when it is rejected with `requeue=False`, its TTL expires, or the length limit is exceeded.
  - The broker adds an `x-death` header recording where and why the message died.
- **Dead Letter Queue (DLQ):** an ordinary durable queue bound to the DLX. No doctor works there, so black marbles wait for inspection.

| Doctor's decision | Call | Broker behaviour |
|---|---|---|
| Treated | `basic_ack(tag)` | Deletes the message, sends the next patient |
| Try again | `basic_reject/basic_nack(tag, requeue=True)` | Back to the head of the same queue, redelivered immediately: an infinite loop for a black marble |
| Toxic | `basic_reject/basic_nack(tag, requeue=False)` | Removed from the queue and dead-lettered to the DLX (silently deleted if the queue has no DLX) |
| No answer (crash) | none | Requeued when the connection closes: the loop above |

`basic_reject` is standard AMQP and handles one message. `basic_nack` is a RabbitMQ extension that adds `multiple=True`. With prefetch 1 they behave the same, and the code uses `basic_reject(requeue=False)`.

**Implementation.**

```
hospital.triage --[standard]-->  room.standard  --reject(requeue=False)--+
                --[emergency]--> room.emergency --reject(requeue=False)--+--> hospital.quarantine (fanout, DLX) --> room.quarantine (DLQ)
```

- [hospital/setup_topology.py](hospital/setup_topology.py):
  - **Quarantine first:** declares the `fanout` exchange `hospital.quarantine` and the durable queue `room.quarantine` **before** the rooms. A missing DLX would make rejected messages vanish.
  - **Both rooms get the trapdoor:** they are declared with `arguments={"x-dead-letter-exchange": "hospital.quarantine"}`.
  - **Not a waiting room:** the quarantine is not in `WAITING_ROOMS`, so it is not bound to the triage platform, and `medecin.py` refuses to treat it.
  - **Old rooms are refused:** queue arguments cannot be changed on an existing queue, so the script stops with a clear message and the command to delete the old room while empty.
- [hospital/medecin.py](hospital/medecin.py):
  - **Inside `try`:** the parsing and the exam.
  - **`except Exception`:** calls `ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)` and logs the raw bytes.
  - **Ack:** only on success.
  - **The next patient comes:** the reject frees the prefetch slot.
  - **CTRL+C:** it raises `KeyboardInterrupt`, which is not an `Exception`, so it still behaves as in Mission 3.
- [hospital/poison.py](hospital/poison.py) (chaos tool): publishes a black marble (`broken-json` or `missing-fields`) to `hospital.triage` with a routing key, never with a queue name.

**How to reproduce.**

```bash
# Rooms created before Mission 4 have no DLX: setup_topology.py stops and prints this command.
docker exec hospital-rabbitmq rabbitmqctl delete_queue room.standard --if-empty
docker exec hospital-rabbitmq rabbitmqctl delete_queue room.emergency --if-empty
python setup_topology.py

python reception.py "Valid One" "sprained ankle"
python poison.py standard broken-json
python reception.py "Valid Two" "mild fever"
python poison.py standard missing-fields
python reception.py "Valid Three" "small cut on the hand"
python ambulance.py
python poison.py emergency broken-json

python medecin.py room.standard Dr-A 2              # terminal 1
python medecin.py room.emergency Dr-E 2             # terminal 2

# Look at the quarantine without removing anything (x-death header):
curl -s -u guest:guest -H 'content-type: application/json' \
  -d '{"count":10,"ackmode":"ack_requeue_true","encoding":"auto"}' \
  http://localhost:15672/api/queues/%2F/room.quarantine/get
```

**Recorded results (2026-12-08, RabbitMQ 4.4.1, pika 1.5.1, Python 3.12.3, WSL2).**

| Test | Result |
|---|---|
| Baseline: Mission 3 code, valid → broken JSON → valid | **Problem reproduced.** "Valid One" treated, then `JSONDecodeError`, exit 1. Restarts #2 and #3 crashed at once. Queue stuck at Ready 2. The broker showed the black marble at the head with `redelivered=True` and "Valid Two" behind it. |
| Migration | The new `setup_topology.py` on the old room: `406 PRECONDITION_FAILED - inequivalent arg 'x-dead-letter-exchange'`, with the hint printed, exit 1. `delete_queue --if-empty` refused the non-empty room. After deletion, the rooms showed `x-dead-letter-exchange = hospital.quarantine`. A second run of the script was a no-op. |
| Main test: 5 standard (3 valid, 2 black) + 3 emergency (2 ambulance, 1 black), Dr-A and Dr-E | **PASSED.** Dr-A: ack, `POISONED ... JSONDecodeError ... rejected (requeue=False)`, ack, `POISONED ... KeyError: 'patient_id'`, ack. Dr-E: ack, ack, `POISONED ... JSONDecodeError`. Every black marble was rejected on its first delivery (`redelivered=False`), and nothing crashed. Final state: `room.standard` 0 / 0, `room.emergency` 0 / 0, `room.quarantine` **3**. |
| Next patient after a reject (3 s exam) | Black marble rejected at 14:34:08; "Valid Four" picked up at 14:34:08 and treated at 14:34:11; "Valid Five" treated at 14:34:14. |
| Quarantine content (4 marbles, requeue mode) | Each has `x-death: queue=room.standard` (or `room.emergency`), `reason=rejected`, `count=1`, `exchange=hospital.triage`, the original routing key, and `delivery_mode=2`. |
| Mission 2 regression | `docker kill --signal=KILL` (exit 137), then `docker start`. With no script run: `room.quarantine` still had 4, both rooms kept their DLX argument, all bindings present. |
| Mission 3 regression | Broker consumers: `ack_required true`, `prefetch_count 1`. Unacked ≤ 1 per room in every sample. |
| Doctor on the quarantine | `python medecin.py room.quarantine` → `Unknown room 'room.quarantine'`, exit 1. |

The first run printed "Valid Three" as picked up and treated in the same second (14:33:28). The WSL2 wall clock stepped back during that run: two queue samples taken at least 1 s apart both read 14:33:27. The 3-second run above shows that the exam time is respected.

**Screenshots for the report:**
- **Queues tab:** `room.quarantine` with Ready 3, and both rooms with the `DLX` feature label.
- **Exchanges → `hospital.quarantine`:** type fanout, with its binding.
- **`room.quarantine` → Get messages** (Ack mode *Nack message requeue true*): the payload and the `x-death` header.
- **Terminal:** the baseline crash traceback next to the new doctor's `POISONED ... sent to quarantine` lines.

**Limits.**
- **A crash that kills the process still loops.** If the doctor dies before `basic_reject` is sent (out of memory, segfault), the marble is redelivered every time. Classic queues have no delivery limit; a quorum queue with `x-delivery-limit` would fix it.
- **Every exception counts as toxic.** A temporary error would also be quarantined. The worker has no external dependency today, so any error comes from the data.
- **Moving to quarantine can fail in a broker crash.** Dead-lettering from a classic queue is at-most-once inside the broker, so a crash at that exact moment can lose the marble.
- **Nobody watches the quarantine yet.** It is unbounded and unmonitored until Mission 5.

---

## Mission 5: Observability (the Director's control room)

**Goal.** The Director works upstairs and can no longer see the Kapla table. Real-time numbers, not logs, must answer five questions:
- Are the doctors keeping up?
- How full are the waiting rooms?
- How long does a treatment take?
- Is the quarantine filling up?
- Do we need another doctor?

The messaging architecture of Missions 1 to 4 is unchanged.

**Concepts, with the hospital analogy.**

| Concept | In the hospital | In the project |
|---|---|---|
| Instrumentation with `prometheus_client` | Every doctor keeps a tally sheet on the wall | Metric objects in each Python process, updated next to `basic_ack` / `basic_reject` |
| `Counter` | "Patients treated: ‖‖‖‖": only goes up, reset when the doctor goes home | `hospital_patients_treated_total`, `..._rejected_total`, `..._published_total` |
| `Gauge` | A sign that is flipped both ways: "busy / free" | `hospital_doctor_busy`; on the broker side `messages_ready`, `consumers` |
| `Histogram` | Boxes "≤ 3 s", "≤ 4 s", "≤ 5 s"…: each treatment drops a token in every box it fits | `hospital_treatment_duration_seconds_bucket{le}` + `_sum` + `_count` |
| `/metrics` endpoint | The sheet hung on the door, readable by anyone passing by | `start_http_server(port)`: a plain-text HTTP page served by a daemon thread |
| Pull model | A clerk walks round every 5 s and copies every sheet; doctors never walk upstairs | Prometheus scrapes each target; `up=0` when a sheet cannot be read |
| `rabbitmq_prometheus` | The building's own sensors on each corridor | Broker metrics on `:15692/metrics` (hospital-wide) and `/metrics/detailed` (per queue) |
| Scrape targets and interval | The clerk's round: which doors, how often | [prometheus/prometheus.yml](prometheus/prometheus.yml): 4 jobs, every 5 s |
| `rate()` | "How many tokens per second over the last minute?", from two copies of a sheet | `rate(hospital_patients_treated_total[1m]) * 60` = patients / min |
| `histogram_quantile()` | "Below which time are 95 % of treatments?", estimated from the boxes | `histogram_quantile(0.95, sum by (le, queue) (rate(..._bucket[1m])))` |
| Grafana panel / dashboard | The Director's screen: one tile per question, coloured by thresholds | [grafana/dashboards/hospital-director.json](grafana/dashboards/hospital-director.json) |

**What is measured where.** Only what the broker cannot know is measured in Python. Waiting patients, patients in a doctor's hands and doctors present come from RabbitMQ.

| Patient lifecycle step | Measured by | Series |
|---|---|---|
| Published (broker confirmed it) | Producer, `--every` mode | `hospital_patients_published_total{source, severity, outcome="confirmed"\|"unroutable"}` (Counter) |
| Received / routed by the platform | RabbitMQ (hospital-wide) | `rabbitmq_global_messages_received_total`, `..._routed_total`, `..._unroutable_returned_total` |
| Waiting in a room | RabbitMQ (per queue) | `rabbitmq_detailed_queue_messages_ready{queue}` (Gauge) |
| Delivered, in a doctor's hands | RabbitMQ (per queue) and doctor (per doctor) | `rabbitmq_detailed_queue_messages_unacked{queue}`, `rabbitmq_global_messages_delivered_consume_manual_ack_total`; `hospital_doctor_busy{queue, doctor}` (Gauge 0/1) |
| Treated (**after** `basic_ack`) | Doctor | `hospital_patients_treated_total{queue, doctor}` (Counter), `hospital_treatment_duration_seconds{queue, doctor}` (Histogram, buckets 0.5 … 60 s) |
| Rejected → quarantine | Doctor and RabbitMQ | `hospital_patients_rejected_total{queue, doctor}` (Counter); `rabbitmq_global_messages_dead_lettered_rejected_total`; `rabbitmq_detailed_queue_messages_ready{queue="room.quarantine"}` |
| Doctors present | RabbitMQ | `rabbitmq_detailed_queue_consumers{queue}` (Gauge) |

**Cardinality.**
- Labels are only `queue` (the RabbitMQ queue name, so PromQL can join with `on(queue)`), `doctor`, `source`, `severity` and `outcome`: a few series per process.
- There is no patient id, ambulance id or exception type as a label.
- `disable_created_metrics()` removes the unused `_created` series.
- Every child series is created at 0 at startup, so `rate()` also sees the first event.

**Implementation.**
- [hospital/medecin.py](hospital/medecin.py):
  - **Metrics page:** the first free port among 8101–8108. If all are taken, the doctor still works but is not monitored.
  - **Busy gauge:** set to 1 at pickup.
  - **On success:** after `basic_ack`, observe the duration (`perf_counter`), `treated.inc()`, busy back to 0.
  - **On a black marble:** after `basic_reject(requeue=False)`, `rejected.inc()`, busy back to 0.
  - **Unchanged:** `basic_qos(1)`, `auto_ack=False`, ack after the exam, reject without requeue, CTRL+C requeue.
- [hospital/reception.py](hospital/reception.py), [hospital/ambulance.py](hospital/ambulance.py):
  - **Publish counter:** counts the publisher-confirm outcome.
  - **Continuous mode:** `--every N` sends one sample patient every N s, serves `/metrics` on 8001 / 8002, and waits with `connection.sleep()` so pika keeps serving heartbeats.
  - **One-shot mode unchanged:** a run that lasts less than a second cannot be scraped, so it opens no port.
  - **Unchanged:** exchange + routing key only, `delivery_mode=2`, confirms, `mandatory=True`, the Post-it adapter.
- **RabbitMQ:** `rabbitmq_prometheus` is already enabled by the official `rabbitmq:4-management` image (`rabbitmq-plugins list -e` → `[E*] rabbitmq_prometheus 4.4.1`), and port 15692 was already published.
  - Its default `/metrics` page **sums all queues** (no `queue` label). Per-room numbers need `/metrics/detailed?family=queue_coarse_metrics&family=queue_consumer_count`.
  - The `rabbitmq` service was left untouched: recreating it would change the node name and lose the stored messages (no data volume).
- [prometheus/prometheus.yml](prometheus/prometheus.yml): `scrape_interval: 5s` (exams last 3–5 s; a `[1m]` rate window then holds 12 samples). It has 4 jobs:
  - `rabbitmq` (aggregated)
  - `rabbitmq-queues` (detailed, 2 families)
  - `hospital-doctors` (`host.docker.internal:8101`–`8108`)
  - `hospital-producers` (`:8001`, `:8002`)
- [docker-compose.yml](docker-compose.yml): `extra_hosts: host.docker.internal:host-gateway` for Prometheus, and the dashboard folder mounted in Grafana.
- **Grafana:** the provisioning folder was `dashboard/`, which Grafana ignores. It was renamed `dashboards/`, and the empty `grafana/dashboards/prometheus.yml` was replaced by the dashboard JSON. It loads into the folder *Hospital* and can also be imported by hand: it uses a `datasource` variable, not a fixed uid.

**The dashboard** ([hospital-director.json](grafana/dashboards/hospital-director.json), uid `hospital-director`, refresh 5 s). `ROOMS` stands for `queue=~"room.standard|room.emergency"`.

| Panel (visualization) | PromQL | Threshold → decision |
|---|---|---|
| Patients treated / min (stat) | `sum(rate(hospital_patients_treated_total[1m])) * 60` | none: compare with arrivals |
| Patients waiting (stat) | `sum by (queue) (rabbitmq_detailed_queue_messages_ready{ROOMS})` | emergency ≥ 5 / ≥ 10, standard ≥ 10 / ≥ 20 → add or move a doctor |
| Quarantine (stat) | `sum(rabbitmq_detailed_queue_messages_ready{queue="room.quarantine"})` | ≥ 1 inspect `x-death`; ≥ 10 fix the producer (more doctors do not help) |
| Doctors on duty (stat) | `sum by (queue) (rabbitmq_detailed_queue_consumers{ROOMS})` | 0 = red → start a doctor now |
| 1. Throughput (time series) | treated: `sum by (queue) (rate(hospital_patients_treated_total[1m])) * 60`; arrived: `sum by (severity) (rate(hospital_patients_published_total{outcome="confirmed"}[1m])) * 60` | arrived > treated for minutes → the room is losing ground |
| 2. Occupancy (time series) | ready and unacked per queue (as above, `..._unacked`) | a line that keeps rising |
| 3. Treatment latency (time series) | avg: `sum by (queue) (rate(..._sum[1m])) / sum by (queue) (rate(..._count[1m]))`; p95: `histogram_quantile(0.95, sum by (le, queue) (rate(hospital_treatment_duration_seconds_bucket[1m])))` | 8 s / 15 s → doctors slower than usual: quality or dependency problem, not staffing |
| 4. Quarantine (time series, line + bars) | depth (above) and `sum by (queue) (rate(hospital_patients_rejected_total[1m])) * 60` | any bar → a producer is sending poison now |
| 5. Doctors on duty / busy / needed (time series) | on duty (above); busy: `sum by (queue) (hospital_doctor_busy)`; needed: arrivals × avg duration via `label_replace(..., "queue", "room.$1", "severity", "(.*)") * on (queue) (...)` | needed > on duty → the queue grows whatever happens; hire until on duty ≥ needed / 0.7 |
| 5. Utilization (gauge) | `sum by (queue) (rate(hospital_treatment_duration_seconds_sum[1m])) / sum by (queue) (rabbitmq_detailed_queue_consumers{ROOMS})` | 70 % plan a doctor, 90 % add one now |

**How to reproduce.**

```bash
docker compose up -d                                  # RabbitMQ, Prometheus :9090, Grafana :3000
pip install -r hospital/requirements.txt              # adds prometheus_client
cd hospital && python setup_topology.py

python medecin.py room.standard Dr-A 5                # terminal 1  -> metrics on :8101
python medecin.py room.emergency Dr-E 3               # terminal 2  -> :8102
curl -s localhost:8101/metrics | grep ^hospital_      # the doctor's tally sheet
python reception.py --every 2.5                       # terminal 3  -> 0.4 patient/s, needs 2 doctors
python ambulance.py --every 5                         # terminal 4  -> 0.2 patient/s, needs 0.6 doctor
python poison.py standard broken-json                 # after ~2 min
python poison.py emergency missing-fields
python medecin.py room.standard Dr-B 5                # terminals 5, 6: the Director hires
python medecin.py room.standard Dr-C 5
```

Prometheus → *Status → Targets*: `rabbitmq`, `rabbitmq-queues` and the running doctors / ramps are `UP`. Empty doctor slots are `DOWN` by design.
Grafana → *Dashboards → Hospital → Hospital Director - Kapla Hospital*.

**Recorded results (2026-12-08 23:20:54 → 23:27:04, RabbitMQ 4.4.1, Prometheus 3.16.0, Grafana 13.3.2, prometheus_client 0.26.0, WSL2 + Docker Desktop).** The values were read from the Prometheus HTTP API during a scripted run of the steps above. Baseline: rooms 0, quarantine 4 (left over from Mission 4).

| Phase | What Prometheus returned | Reading |
|---|---|---|
| A: Dr-A (standard, 5 s) and Dr-E (emergency, 3 s), no patient | targets 8101, 8102 `up`; consumers 1 / 1; every `hospital_*` series exported at `0.0` | doctors visible before their first patient |
| B +60 s: arrivals 24 / min standard, 12 / min emergency | treated 11.17 / 11.52 per min; waiting standard 10; utilization standard 0.93, emergency 0.58; needed 1.99 / 0.60 | standard overloaded, as computed (0.4 × 5 s = 2 doctors) |
| B +120 s | treated 12.01 / 12.01; waiting standard **22**; growth `deriv` +12.01 / min; utilization 1.00; avg 5.00 s / 3.00 s; **p95 5.95 s / 3.95 s** | arrivals − treatments = 24 − 12 = +12 / min, exactly the growth |
| C +30 s after 2 poisons | quarantine 4 → **5**; rejected / min emergency 1.06; broker dead-lettered / min 1.06; waiting standard 30 | the emergency poison was rejected at once; the standard one was still in line behind ~30 patients |
| D +60 s: Dr-B, Dr-C hired (ports 8103, 8104 `up`) | consumers standard **3**; busy 3; treated standard **35.33 / min**; growth **−13.52 / min**; waiting 19; quarantine **6** (standard poison reached Dr-C) | capacity 36 / min > 24 arrivals: the queue drains |
| D +150 s | treated 36.01; growth −12.01 / min; waiting 1 | drain rate = 36 − 24 = 12 / min |
| E: arrivals stopped, rooms drained | ready / unacked 0 / 0 in both rooms; quarantine 6 | |

**Exact reconciliation (raw `/metrics` pages, logs, broker counters).**

| Count | Value |
|---|---|
| Published, confirmed | reception 123 + ambulance 62 = **185**, unroutable 0; plus 2 poisons |
| Broker `received` = `routed` = `delivered (manual ack)` | **187** each |
| Treated (counters) | Dr-A 62 + Dr-B 31 + Dr-C 30 = **123** standard; Dr-E **62** emergency; total **185** = broker `acknowledged` 185 |
| Rejected (counters) | Dr-E 1 + Dr-C 1 = **2** = broker `dead_lettered_rejected` 2 = quarantine 4 → 6 |
| Log lines vs counters | treated / POISONED lines equal the counters for all 4 doctors |
| Histogram | Dr-A: `le="5.0"` 0, `le="6.0"` 23, `_sum` 115.02 for 23 treatments (5.0008 s each) |

**Grafana check.**
- All 16 panel queries were replayed through Grafana's own query API (`/api/ds/query`) over the experiment window, and every one returned data. Examples: waiting standard max 30, doctors on duty standard max 3, needed standard max 2.00, utilization standard max 1.00, quarantine 4 → 6.
- **Regression:** one-shot `reception.py` and `ambulance.py "AMB-07|…"` print and route exactly as before and open no port.

**Proof: the Grafana dashboard after the run** (screenshot taken by the student in the browser, *Last 15 minutes*, refresh 5 s):

![Hospital Director dashboard in Grafana after the Mission 5 run](screenshots/mission5-grafana-dashboard.png)

What the screenshot shows, matching the recorded values above:
- **1. Patient throughput:**
  - Treated standard (yellow) climbs to about 12 / min with one doctor, then to the **36.0 / min** maximum after the two hires.
  - Treated emergency (green) holds about **12.0 / min**.
  - The dashed "arrived" lines sit above the treated standard line until the hires.
  - The tooltip at 23:28:00 reads 0.0 for both rooms, once arrivals had stopped and the rooms were empty.
- **2. Waiting room occupancy:**
  - `room.standard` rises to a maximum of **30** while it was overloaded, then drains to 0 at about 23:26:30.
  - The small peak just after 23:27 is the one-shot regression test (3 standard patients and 1 emergency, emergency max 1).
- **3. Treatment duration:** the averages are flat at 5.00 s (standard) and 3.00 s (emergency). The dashed p95 lines sit near 6 s and 4 s, which is the bucket estimate (5.95 s / 3.95 s) explained in *Limits*.
- **4. Quarantine:** the line goes 4 → 5 → 6, and the red bars show the rejection rate (about 1 / min) during the minute after each of the two poisoned patients was rejected.

Still to capture if the report needs them: the Prometheus *Status → Targets* page while doctors are running, and a `curl localhost:8101/metrics` output.

**Limits.**
- **p95 is an estimate.** Every 5.0008 s exam falls into the `(5, 6]` bucket, and `histogram_quantile` interpolates linearly inside it, so it returns 5.95 s while the exact average (`_sum / _count`) is 5.00 s. Finer buckets give a finer estimate.
- **`rate()[1m]` reacts with up to one minute of delay.** 15 s after the producers stopped, treated / min still read 22.92.
- **Utilization does not drop right after hiring.** It stays near 100 % while the backlog is drained (0.98 with 3 doctors at D +60 s). Read it together with the queue growth (−13.5 / min) and "needed" (2.0 < 3 on duty).
- **Poison waits in line.** The quarantine metrics move only when a doctor reaches the poisoned patient. The emergency poison was rejected in the same second (23:23:25); the standard one, behind ~30 patients, was rejected 60 s later (23:24:25, by Dr-C, once 3 doctors were working).
- **"Doctors needed" has two conditions.**
  - It needs producers running in `--every` mode: one-shot runs are only counted by the broker's global counters.
  - It maps `severity` to `room.<severity>` in PromQL, so the dashboard knows the nurse's rule; the producers still do not.
- **A patient may be counted twice.** `basic_ack` is asynchronous: if the connection dies just after the ack is sent, the patient can be redelivered and counted twice (at-least-once; not observed).
- **The WSL2 setup needs care.**
  - Prometheus reaches the WSL processes through `host.docker.internal` (Docker Desktop). A port just opened becomes reachable only after about 1 s.
  - A 9th doctor is not monitored (this path was not tested).
- **No alert rules.** There are only coloured thresholds; Prometheus/Grafana alert rules were not configured.
- **Old quarantine messages stay.** The 4 Mission 4 messages were kept in quarantine (now 6).

---

## Mission 6: Scenario

For example, the system could detect when the standard queue starts getting overloaded or when the emergency queue receives an unusually high number of requests. Instead of having to constantly check the dashboard, the director would be notified when the hospital's situation changes.

I was thinking of having different status levels for the emergency department:

Good: The emergency queue is under control and doctors can handle incoming patients.

Warning: The number of incoming emergency requests is increasing, and the queue is starting to grow.

Critical: The queue is growing faster than doctors can treat patients, and waiting times are becoming too high.

Full: The emergency department has reached its defined capacity.

Collapse: The system is no longer able to handle the incoming workload properly, and immediate attention is required.

These alerts could be triggered automatically using the metrics collected by Prometheus and displayed in Grafana. This would give the director a quick overview of the hospital's situation and help identify problems before they become more serious.

---

## Project layout

```
docker-compose.yml          RabbitMQ, Prometheus, Grafana
prometheus/prometheus.yml   scrape jobs: RabbitMQ (aggregated + per queue), doctors, producers
grafana/provisioning/       datasource (Prometheus) and dashboard provider
grafana/dashboards/         hospital-director.json (the Director's dashboard)
screenshots/                evidence images (Mission 5 Grafana dashboard)
hospital/
  hospital_common.py        connection settings and exchange name (no queue names)
  setup_topology.py         exchange, queues, bindings, quarantine (DLX + DLQ)
  reception.py              standard producer (--every N: continuous, /metrics on 8001)
  ambulance.py              emergency producer + Post-it adapter (--every N: /metrics on 8002)
  medecin.py                worker (doctor), rejects black marbles to the quarantine, /metrics on 8101-8108
  poison.py                 chaos tool: publishes a black marble
evolution-architecture-diagrams.md  Mermaid diagrams of the architecture, mission by mission
prompts.md                  the prompts sent to the AI
prompt_log.md               prompts, responses and recorded experimental results
```
