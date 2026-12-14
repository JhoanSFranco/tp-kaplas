# Evolution of the architecture, mission by mission

These diagrams show how the Kapla hospital grows from the tightly coupled ramps of Phase 2
into the RabbitMQ architecture built in Phase 6. Each mission diagram keeps the elements of the previous one
and highlights in **green** what the mission adds. Mission 6 is drawn with **dashed** borders: it is a
design, not implemented yet (see [prompt_log.md](prompt_log.md), Entries 15 and 17).

Names are the real ones from the code: [hospital/setup_topology.py](hospital/setup_topology.py),
[hospital/medecin.py](hospital/medecin.py), [docker-compose.yml](docker-compose.yml),
[prometheus/prometheus.yml](prometheus/prometheus.yml).

| Step | Kapla idea | RabbitMQ / Python feature added | Status |
|---|---|---|---|
| Before | Ramps lead straight to the doctors | none (point-to-point) | Physical crash test only |
| Mission 1 | Triage nurse on a sorting platform | Direct exchange, routing keys, bindings, queues | PASSED |
| Mission 2 | Reinforced arch that keeps its marbles | `durable=True`, `delivery_mode=2`, publisher confirms | PASSED |
| Mission 3 | Playmobil holds one marble at a time | `basic_qos(prefetch_count=1)`, manual `basic_ack` | PASSED |
| Mission 4 | Trapdoor to a quarantine box | DLX `hospital.quarantine`, DLQ `room.quarantine`, `basic_reject(requeue=False)` | PASSED |
| Mission 5 | Director's office upstairs | `prometheus_client`, `rabbitmq_prometheus`, Prometheus, Grafana | PASSED |
| Mission 6 | Triage bracelets, melting ice marbles, alarm bell | Priority queues, TTL + audit DLX, alert levels | Design only |

---

## Before Phase 6: tight coupling (Phase 2)

The ramps lead directly under the doctors' arches. There is no buffer: a burst of marbles hits the
doctors at full speed and the marbles that cannot be caught are lost.

```mermaid
flowchart LR
    R["Gentle ramp<br/>standard patients"] -->|"direct push"| D1["Doctor arch 1"]
    A["Steep ramp<br/>ambulances"] -->|"direct push"| D2["Doctor arch 2"]
    A -. "burst: no buffer" .-> L(["Lost marbles<br/>dropped messages"])
    R -. "doctor busy" .-> L

    classDef lost fill:#fde2e2,stroke:#c62828,color:#000
    class L lost
```

---

## Mission 1: Decoupling (the triage nurse)

The producers only know the sorting platform (exchange) and the patient's colour (routing key).
They never name a queue. The nurse's rules (bindings) decide which corridor each marble takes.

```mermaid
flowchart LR
    R["reception.py<br/>gentle ramp"] -->|"routing key: standard"| X{{"hospital.triage<br/>direct exchange<br/>(the nurse)"}}
    A["ambulance.py<br/>steep ramp"] --> P["post_it_adapter()<br/>legacy text to JSON"]
    P -->|"routing key: emergency"| X
    X -->|"binding: standard"| QS[("room.standard")]
    X -->|"binding: emergency"| QE[("room.emergency")]
    T["setup_topology.py<br/>only file that knows queue names"] -.->|"declares"| X

    classDef new fill:#d4f7d4,stroke:#2e7d32,color:#000
    class X,QS,QE,P,T new
```

---

## Mission 2: Fault tolerance (the reinforced arch)

The platform and the corridors are written to disk (`durable=True`) and every patient is persistent
(`delivery_mode=2`). `mandatory=True` and publisher confirms make sure a patient is never lost silently
before reaching a room. After a broker restart, the waiting patients are still there.

```mermaid
flowchart LR
    R["reception.py"] -->|"delivery_mode=2<br/>mandatory=True<br/>confirm_delivery()"| X
    A["ambulance.py + adapter"] -->|"delivery_mode=2<br/>mandatory=True<br/>confirm_delivery()"| X

    subgraph B["RabbitMQ broker: restart-proof"]
        X{{"hospital.triage<br/>direct, durable=True"}}
        X -->|"standard"| QS[("room.standard<br/>durable=True")]
        X -->|"emergency"| QE[("room.emergency<br/>durable=True")]
        DISK[("Disk<br/>persistent messages")]
        QS --- DISK
        QE --- DISK
    end

    X -. "no matching room: returned, UnroutableError" .-> R

    classDef new fill:#d4f7d4,stroke:#2e7d32,color:#000
    class DISK new
```

---

## Mission 3: Load balancing (the Playmobil bottleneck)

Each doctor receives one patient at a time (`prefetch_count=1`) and asks for the next one only after
`basic_ack`. Two doctors on the same room share the work. If a doctor crashes before the ack, the
patient goes back to the room.

```mermaid
flowchart LR
    X{{"hospital.triage"}} -->|"standard"| QS[("room.standard")]
    X -->|"emergency"| QE[("room.emergency")]

    QS -->|"1 patient at a time"| DA["medecin.py Dr-A<br/>prefetch_count=1"]
    QS -->|"1 patient at a time"| DB["medecin.py Dr-B<br/>prefetch_count=1"]
    QE -->|"1 patient at a time"| DC["medecin.py Dr-C<br/>prefetch_count=1"]

    DA -. "basic_ack" .-> QS
    DB -. "basic_ack" .-> QS
    DC -. "basic_ack" .-> QE

    classDef new fill:#d4f7d4,stroke:#2e7d32,color:#000
    class DA,DB,DC new
```

The life of one patient (message) in Mission 3:

```mermaid
sequenceDiagram
    participant Q as room.standard
    participant D as Dr-A (prefetch=1)
    Q->>D: deliver patient 1 (Ready to Unacked)
    Note over Q,D: Patient 2 stays Ready: Dr-A's hands are full
    D->>D: examination (5 s)
    D->>Q: basic_ack (patient 1 deleted)
    Q->>D: deliver patient 2
    Note over D: Dr-A crashes before the ack
    Q-->>Q: patient 2 back to Ready (redelivered=True)
```

---

## Mission 4: Chaos engineering (the poisoned marble)

Every room gets a trapdoor (`x-dead-letter-exchange`). When a doctor cannot read a marble
(broken JSON, missing fields), it rejects it with `requeue=False`. The broker moves it to the quarantine
box instead of handing it back forever, and the next patient is treated.

```mermaid
flowchart LR
    R["reception.py"] -->|"standard"| X{{"hospital.triage<br/>direct"}}
    A["ambulance.py"] -->|"emergency"| X
    PO["poison.py<br/>black marble"] -->|"standard or emergency"| X

    X --> QS[("room.standard<br/>x-dead-letter-exchange")]
    X --> QE[("room.emergency<br/>x-dead-letter-exchange")]

    QS --> D1["medecin.py"]
    QE --> D2["medecin.py"]

    D1 -->|"good patient: basic_ack"| OK(["Treated"])
    D2 -->|"good patient: basic_ack"| OK
    D1 -->|"black marble:<br/>basic_reject(requeue=False)"| QS
    D2 -->|"black marble:<br/>basic_reject(requeue=False)"| QE

    QS -. "dead-lettered" .-> DLX{{"hospital.quarantine<br/>fanout DLX"}}
    QE -. "dead-lettered" .-> DLX
    DLX --> DLQ[("room.quarantine<br/>DLQ, x-death header")]

    classDef new fill:#d4f7d4,stroke:#2e7d32,color:#000
    class PO,DLX,DLQ new
```

---

## Mission 5: Observability (the Director's control room)

Each doctor and each continuous ramp keeps a tally sheet on an HTTP `/metrics` page. RabbitMQ exposes
its own sensors through the `rabbitmq_prometheus` plugin. Prometheus walks round every 5 s and copies
every sheet (pull model). Grafana shows the Director's dashboard.

```mermaid
flowchart LR
    subgraph H["Hospital processes on the host"]
        R["reception.py --every N<br/>:8001/metrics"]
        A["ambulance.py --every N<br/>:8002/metrics"]
        D["medecin.py doctors<br/>:8101-8108/metrics"]
    end

    subgraph DK["Docker Compose"]
        RMQ["RabbitMQ 4<br/>rabbitmq_prometheus :15692<br/>/metrics and /metrics/detailed"]
        PR["Prometheus :9090<br/>scrape every 5 s"]
        GR["Grafana :3000<br/>Hospital Director dashboard"]
    end

    R -->|"AMQP publish"| RMQ
    A -->|"AMQP publish"| RMQ
    RMQ -->|"AMQP deliver"| D

    PR -->|"GET (pull)"| R
    PR -->|"GET (pull)"| A
    PR -->|"GET (pull)"| D
    PR -->|"GET (pull)"| RMQ
    GR -->|"PromQL: rate(), histogram_quantile()"| PR
    DIR(["Hospital Director"]) --> GR

    classDef new fill:#d4f7d4,stroke:#2e7d32,color:#000
    class PR,GR,DIR new
```

| KPI on the dashboard | Comes from |
|---|---|
| 1. Patients treated per minute | `hospital_patients_treated_total` (Counter, doctors) |
| 2. Waiting room occupancy | `rabbitmq_detailed_queue_messages_ready` (broker) |
| 3. Treatment duration, average and p95 | `hospital_treatment_duration_seconds` (Histogram, doctors) |
| 4. Quarantine | `hospital_patients_rejected_total` (doctors) + `room.quarantine` depth (broker) |
| 5. Doctor capacity | `rabbitmq_detailed_queue_consumers` (broker) + `hospital_doctor_busy` (Gauge, doctors) |

---

## Mission 6: Priority triage, 30-second telemetry and alert levels (design, not implemented)

Three ideas on top of Mission 5:

1. **Triage bracelets (priority queues).** Rooms are declared with `x-max-priority`. Producers set
   `priority` from the triage level, so a patient in hemorrhagic shock overtakes waiting minor patients.
2. **Melting ice marbles (telemetry TTL).** Ambulance vital signs and ECG go to their own queue with
   `x-message-ttl=30000`. Expired readings are dead-lettered to an audit buffer and are never used as
   current clinical data. The consumer also checks `measured_at` itself, because the broker TTL only counts
   time spent waiting in the queue.
3. **Alarm bell (alert levels).** Prometheus alert rules turn the metrics into the emergency department
   status: Good, Warning, Critical, Full, Collapse.

```mermaid
flowchart LR
    R["reception.py<br/>priority 1-2"] -->|"standard"| X{{"hospital.triage<br/>direct"}}
    A["ambulance.py<br/>priority from triage level"] -->|"emergency"| X
    A -->|"telemetry<br/>vitals, ECG, measured_at"| X

    X --> QS[("room.standard<br/>x-max-priority")]
    X --> QE[("room.emergency<br/>x-max-priority")]
    X --> QT[("telemetry.vitals<br/>x-message-ttl=30000")]

    QS --> D["medecin.py doctors<br/>highest priority first"]
    QE --> D
    QT --> M["monitor.py<br/>rejects data older than 30 s"]

    QS -. "poisoned" .-> DLX{{"hospital.quarantine"}} --> DLQ[("room.quarantine")]
    QE -. "poisoned" .-> DLX
    QT -. "expired after 30 s" .-> AUD{{"hospital.audit<br/>fanout DLX"}}
    M -. "too old: basic_reject(requeue=False)" .-> QT
    AUD --> AQ[("audit.stale-telemetry<br/>never clinical data")]

    PR["Prometheus<br/>alert rules"] -->|"Good / Warning / Critical / Full / Collapse"| AL(["Director notified"])

    classDef planned fill:#fff8e1,stroke:#f9a825,stroke-dasharray:5 5,color:#000
    class QT,M,AUD,AQ,PR,AL planned
```

Inside one priority room, the order is FIFO per priority level, not per arrival:

```mermaid
flowchart LR
    IN["Arrivals:<br/>sprain, cut, mild burn,<br/>then hemorrhagic shock"] --> Q

    subgraph Q["room.emergency with x-max-priority=5"]
        P5["priority 5: hemorrhagic shock"]
        P2["priority 2: sprain, cut, mild burn (FIFO)"]
    end

    P5 -->|"delivered first"| D["Next free doctor<br/>prefetch_count=1"]
    P2 -->|"after all higher priorities"| D

    classDef planned fill:#fff8e1,stroke:#f9a825,stroke-dasharray:5 5,color:#000
    class P5,P2 planned
```

Proposed emergency department status levels (from the Mission 6 scenario in the [README](README.md)):

```mermaid
stateDiagram-v2
    direction LR
    Good --> Warning: emergency arrivals increasing, queue starts to grow
    Warning --> Critical: queue grows faster than doctors treat, waits too long
    Critical --> Full: queue reaches its defined capacity
    Full --> Collapse: workload no longer handled
    Collapse --> Critical: doctors added (scale-out)
    Critical --> Warning: backlog shrinking
    Warning --> Good: queue under control
```
