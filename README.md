# Kapla Hospital: RabbitMQ asynchronous architecture

Practical assignment *Architecture of Distributed Systems: RabbitMQ, From Physics to Code*.
The physical Kapla hospital (ramps, sorting platform, corridors, Playmobil doctors, Post-it adapter)
is translated into RabbitMQ and Python (`pika`), one Phase 6 mission at a time.

This README explains how to run the project and how each mission was validated so far.
The full reasoning, exact prompts and raw outputs are in [prompt_log.md](prompt_log.md) (entries cited below).

## Validation status

| Mission | Topic | Success criteria (assignment) | Status | Evidence |
|---|---|---|---|---|
| 1 | Decoupling (the triage nurse) | Direct exchange, routing key, binding | **PASSED** (run 2, after a failed run 1) | Entries 5, 6 |
| 2 | Fault tolerance (the reinforced ark) | `durable=True`, `delivery_mode=2` | **PASSED** | Entries 7, 8 |
| 3 | Load balancing (the Playmobil bottleneck) | `basic_qos(prefetch_count=1)`, `basic_ack` | **PASSED** | Entry 9 |
| 4 | Chaos engineering (the poisoned marble) | DLX, DLQ, `basic_reject(requeue=False)` / `basic_nack` | **PASSED** | Entry 10 (design); results below |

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

The producers never name a queue. They only know the exchange and the routing key ([hospital/hospital_common.py](hospital/hospital_common.py)).

## Setup

Requirements: Docker, Python 3.10+.

```bash
# 1. Broker (RabbitMQ 4 + Management UI). Prometheus/Grafana are not needed for Missions 1 to 4.
docker compose up -d rabbitmq
#    Management UI: http://localhost:15672  (guest / guest)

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

## Project layout

```
docker-compose.yml          RabbitMQ (+ Prometheus and Grafana, prepared for Mission 5)
hospital/
  hospital_common.py        connection settings and exchange name (no queue names)
  setup_topology.py         exchange, queues, bindings, quarantine (DLX + DLQ)
  reception.py              standard producer
  ambulance.py              emergency producer + Post-it adapter
  medecin.py                worker (doctor), rejects black marbles to the quarantine
  poison.py                 chaos tool: publishes a black marble
prompts.md                  the prompts sent to the AI
prompt_log.md               prompts, responses and recorded experimental results
```
