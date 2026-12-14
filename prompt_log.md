# Prompt Log: RabbitMQ Hospital Architecture (Kapla TP)

**AI used:** Claude (Anthropic), Claude Code CLI
**Course:** Architecture of Distributed Systems: RabbitMQ, From Physics to Code

> Convention: when the original prompt was written in Spanish, both the original (ES) and its English translation (EN) are given. Responses are summarized in English.

---

## Entry 1: Setup and context reading

**Phase / Mission:** Preliminary (before Phase 1)

**Prompt (original, ES):**
> Antes de iniciar el trabajo quiero que entiendas que se tiene que hacer en ingles, aunque yo te hable en español, estamos haciendo una tarea, el profesor quiere que usemos IA pero sin abusar, quiero que lleves un log de los prompts que te envie y de las respuestas que me des antes de iniciar quisiera que leyeras el contexto de lo que vamos a hacer en @"sujet_de_tp_architecture_asynchrone (1) en-US.md" no hagas ninguna modificacion, ademas en algunos caso pon el promt que mando en español junto a su traduccion dentro del log

**Prompt (translation, EN):**
> Before starting the work, I want you to understand that everything must be done in English, even if I talk to you in Spanish. We are doing an assignment, and the professor wants us to use AI without overusing it. I want you to keep a log of the prompts I send you and the answers you give me. Before starting, please read the context of what we are going to do in "sujet_de_tp_architecture_asynchrone (1) en-US.md". Do not make any modifications. Also, in some cases, put the prompt I send in Spanish together with its translation in the log.

**Response (summary):**
- Read the assignment without modifying it. It has 6 phases: the Kapla mock-up (SPOF and clustering, tight coupling and saturation, sorting chamber with exchange and rate limiting, FIFO queues and backpressure, Playmobil workers and `basic_ack`) and Phase 6, the AI investigation with 6 missions (Exchange/Routing/Binding, persistence, `prefetch_count=1` + `basic_ack`, DLX/DLQ, Prometheus/Grafana observability, free scenario).
- Confirmed the working rules: all deliverables in English; the AI acts as an architect/translator of the physical manipulations, not as a code generator for the whole project (per the "Rule of the Game" in Phase 6).
- Created this Prompt Log file.

---

## Entry 2: Phase 1, reading the physical model from the photo

**Phase / Mission:** Phase 1 (Aesthetics vs. Resilience / SPOF), plus a first reading of the whole mock-up
**Attachment:** `WhatsApp Image 2026-12-02 at 2.28.35 PM.jpeg`

**Prompt (original, ES, intro line):**
> vamos a empezar por la primera fase puedes revisar la foto que es @"WhatsApp Image 2026-12-02 at 2.28.35 PM.jpeg"

**Prompt (translation, EN, intro line):**
> Let's start with the first phase. Can you review the photo "WhatsApp Image 2026-12-02 at 2.28.35 PM.jpeg"?

**Prompt (main body, written in EN):**
> I am working on a Distributed Systems Architecture practical assignment about RabbitMQ. I have attached the assignment instructions and a picture of the physical hospital architecture we built using Kapla blocks.
>
> Our physical model uses arrival ramps, a central sorting platform, waiting corridors, reinforced examination rooms and a folded Post-it acting as an adapter. Marbles represent patient messages, and Playmobil doctors represent Python workers.
>
> Analyze the picture and identify the physical components that can be translated into an asynchronous messaging architecture. Distinguish what is actually visible from what is described in the assignment.
>
> We will progressively translate this model into software using RabbitMQ and Python with the pika library, following the five technical missions of Phase 6.
>
> Act as a technical advisor rather than completing the entire assignment at once. Explain the concepts behind each decision and only implement the specific components requested in each mission. Keep the implementation simple, coherent and suitable for an academic practical assignment.
>
> For now, do not generate any code. Focus on understanding the physical architecture.

**Response:**

### A. What is actually visible in the photo

| # | Physical element (visible) | Where in the photo | Messaging translation |
|---|---|---|---|
| 1 | **Massive, interlocked building**: thick pillars made of stacked, cross-laid Kapla blocks and a continuous flat roof of Kapla laid side by side. Two openings separated by a shared central pillar. | Top right | **RabbitMQ cluster** hosting the two exam rooms. The interlocking is the Phase 1 remediation: nodes that depend on each other, so no single pillar is a SPOF. |
| 2 | **Seam in the roof**: the roof is made of two slabs that meet in the middle. | Top of the building | Two halves of the cluster. If they separate, that is a **network partition** (split-brain risk), which is the reason **quorum queues** (Raft majority) exist. |
| 3 | **Raised floor**: a flat floor of Kapla laid on at least two layers (visible on the edges). | Whole base | The "2-layer ground" constraint. It reads as the **infrastructure layers** under the broker (host/OS, then container/network). In the hospital story it is protection against a hostile environment ("rats" = hostile network, which calls for TLS and authentication). |
| 4 | **Large flat area** in front of the building | Centre | **Sorting platform = Exchange** (neutral surface, no storage). |
| 5 | **Diagonal Kapla on edge** forming lanes that lead toward the building openings | Centre to top right | **Queues (corridors)** linking the exchange to each exam room. The bindings decide which lane a marble enters. |
| 6 | **Two raised structures with inclined planks**: a high stack (about 5 to 6 layers) on the left and a lower stack on the bottom right. | Left and bottom right | **Producers / arrival ramps**: one gentle (standard traffic), one steep (ambulance, emergencies). |
| 7 | **Folded, curved Post-it** standing at the junction between the left ramp and the platform | Centre-left | **Adapter / glue code** at the 90° turn: converts the "legacy ambulance" flow into the format the platform expects. |

### B. Described in the assignment but not visible (or not verifiable) in the photo

- **Marbles** (messages) and their **colours** (routing keys: emergency vs. standard, plus the black "poisoned" marble).
- **Playmobil doctors** (the `medecin.py` workers) and the **nurse** (a person, so the routing logic, i.e., the exchange plus its bindings).
- **The funnel (rate limiting):** some guides seem to narrow the flow, but a clear single-marble bottleneck cannot be confirmed from this angle.
- **Corridor width = exactly one marble** (strict FIFO): cannot be measured from the photo.
- **Which ramp is the steep ambulance ramp:** from the Post-it's position, it is *probably* the left ramp (the Post-it sits at the 90° turn), but this must be confirmed by the team.
- **The original "Japanese-style" arches** (before the earthquake): the photo shows only the **reinforced** version.

### C. Phase 1 reading: SPOF vs. resilience

- **Before (described):** two independent, minimalist arches (four slender pillars plus a roof). Elegant but fragile: one hit on the table and each arch falls on its own. In software terms this is a **single RabbitMQ node** with classic queues. If that node or container restarts, every queue on it becomes unavailable.
- **After (visible):** interlocked pillars plus a shared roof. Each block is held by the ones around it, so one hit no longer brings the structure down. In software terms this is a **cluster of 3 nodes** (an odd number, so a majority exists) with **quorum queues**. Each queue is replicated on several nodes through the Raft protocol, a leader is elected, and the queue stays available as long as a majority (2 of 3) of nodes is alive.
- **Trade-off (aesthetics vs. resilience):** the reinforced build uses many more blocks and is heavier. Likewise, quorum queues cost disk, network and latency (every message is replicated before it is confirmed). Availability is paid for with resources.

### D. Honest critique ("outside revelator")

- **Strong:** the exam-room building is clearly the most robust part. Thick interlocked pillars and the shared central pillar make it look like a real cluster.
- **Weak point 1:** the **guide rails (queues/routing)** are single Kapla blocks standing on edge and not interlocked. A table strike would move them before it moved the building. In software terms, a resilient broker is useless if the routing layer or the client connections are fragile. Reliability must hold from end to end.
- **Weak point 2:** the **roof seam** is a possible split point (partition), which is a good argument to present for quorum queues and majority voting.
- **Weak point 3:** the **ramps lead fairly directly** toward the platform. Without a clear funnel this is still the Phase 2 problem (a load spike with no buffer).

### E. Questions back to the team

1. Which ramp is the ambulance (steep) one? Is the Post-it on that ramp?
2. How many exam rooms / specialties are planned (2 openings are visible)? This will define the queues and routing keys in Mission 1.
3. Do you have a photo of the original minimalist arches before the "earthquake", to show the before/after in the report?

---

## Entry 3: Mission 1, Decoupling (The Triage Nurse)

**Phase / Mission:** Phase 6, Mission 1

**Prompt (written in EN):**
> Before continuing, a small clarification regarding your previous analysis: the steep ramp on the right side of the picture represents the ambulance entrance, while the ramp on the left represents standard patient arrivals. We have two examination rooms, as you correctly identified. Keep this in mind when referring to our physical model.
>
> Based on your previous analysis of our physical model, I would like to investigate the first mission of Phase 6: Decoupling.
>
> For our initial architecture, we will consider the two examination rooms visible in the picture.
>
> In our physical model, patients arrive through the ramps and reach the central sorting platform. The nurse identifies the colour of each marble and directs it towards the appropriate waiting corridor. The ambulance does not need to know the location of the examination rooms or whether a doctor is currently available.
>
> You previously identified the central platform as an exchange, the corridors as queues, and the connections between them as bindings.
>
> I would now like to understand how these components work together in RabbitMQ.
>
> - How can the producer send a patient without knowing the destination queue?
> - How can the colour of a marble determine which waiting corridor receives the patient?
> - Which type of exchange would be most appropriate for our architecture, and why?
> - What would happen if we added a third examination room in the future? Would we need to modify the producer?
>
> Propose a simple routing architecture based on our physical construction, including a diagram showing the journey of a patient from the arrival ramp to the examination room.
>
> For now, focus on the conceptual design and explain the technical decisions before we start implementing them in Python.

**Correction applied (from the team):** the steep ramp on the **right** is the ambulance entrance; the ramp on the **left** is for standard arrivals. This corrects my Entry 2 guess. There are two examination rooms.

**Response:**

### 0. Physical-to-RabbitMQ mapping (updated)

| Physical model | RabbitMQ concept | Proposed name |
|---|---|---|
| Left ramp (gentle) | Producer: standard arrivals | `reception.py` |
| Right ramp (steep) | Producer: ambulance | `ambulance.py` |
| Folded Post-it in the 90° turn | Adapter (glue code in the ambulance producer, before publishing) | function inside `ambulance.py` |
| Central sorting platform | **Exchange** | `hospital.triage` |
| Colour of the marble | **Routing key** | `emergency` / `standard` |
| Nurse's sorting rule ("red goes left") | **Binding** (exchange to queue, with a binding key) | 2 bindings |
| Waiting corridors | **Queues** | `room.emergency`, `room.standard` |
| Playmobil under each arch | Consumer / worker | `medecin.py` |

### 1. How can the producer send a patient without knowing the destination queue?

In RabbitMQ a producer **never writes into a queue directly**. It publishes to an **exchange** and attaches a **routing key** (a label). The message is the marble, and the routing key is its colour.

The producer only knows two things: the name of the platform (`hospital.triage`) and the label of its patient (`emergency` or `standard`). It does not know how many queues exist, what they are called, or whether a doctor is available. That is **decoupling**: the ambulance drops the marble on the tray and leaves.

Practical consequence: the producer declares only the exchange. The **queues and bindings are declared by the consumer side** (or by a setup script). Ownership is separated: the ramps own the platform entrance, and the rooms own their corridors.

### 2. How does the colour decide the corridor?

Through **bindings**. A binding is a rule stored in the exchange: "messages with key X go to queue Y". When a marble arrives, the exchange compares its routing key with the binding keys and copies it into every matching queue.

```
binding:  hospital.triage --[emergency]--> room.emergency
binding:  hospital.triage --[standard] --> room.standard
```

The nurse does not "think" or keep marbles. She applies the rules instantly. An exchange **stores nothing**: if no binding matches, the marble falls off the platform (the message is **dropped silently**). To catch those "lost patients" later, we can use `mandatory=True` on publish or an **alternate exchange** that acts as a reception desk for unroutable patients. This is optional for now.

Design choice: use **meaningful keys** (`emergency`, `standard`) rather than literal colours (`red`, `green`). The colour is only the physical encoding; the key describes the medical meaning. The mapping table (red = `emergency`, other colours = `standard`, black = poisoned, see Mission 4) stays in the report.

### 3. Which exchange type?

| Type | Rule | Fit for us |
|---|---|---|
| **Direct** | exact match on the routing key | **Recommended now.** One colour gives one corridor, which is exactly what the nurse does. Simple and readable. |
| Topic | pattern match on dotted keys (`emergency.*`, `*.cardiology`) | Good **evolution**, if a patient carries two pieces of information (priority + specialty), e.g. `emergency.cardiology`. |
| Fanout | copies to every queue, ignores the key | Wrong: every patient would go to every room. Useful only for broadcasts (e.g. "hospital alert"). |
| Headers | matches on message headers | Too complex for our needs. |

**Decision: Direct Exchange.** It matches the physical model one-to-one, and it keeps emergencies in their **own queue**. That protects them from **starvation** (Phase 4): a flood of standard patients can never block an ambulance patient, because they never share a corridor.

### 4. Adding a third examination room

Physically, you build a new arch and a new corridor, and tell the nurse a new rule. You do **not** touch the ramps.

In RabbitMQ:
- **Same category of patients, more capacity** (e.g. a second emergency doctor): this is not a new queue. You add a second worker to `room.emergency` (Phase 5 scale-out with round-robin). There is **no change** to the producer or the exchange.
- **New specialty** (e.g. `pediatrics`): declare `room.pediatrics` and add a binding `pediatrics -> room.pediatrics`. The **existing producers are not modified**. Only the producer that generates the new kind of patient needs to emit the new routing key, and it still knows nothing about queues.
- **Watch out:** if a producer sends a key that no binding covers yet, the message is lost (see the alternate exchange note in section 2).

This is the main gain of decoupling: **the topology can change without redeploying the producers.**

### 5. Where the Post-it fits

The ambulance comes from a "legacy system" at a 90° angle. The adapter (Post-it) **converts the ambulance's format into the hospital's standard message format** (e.g. a common JSON with `patient_id`, `severity`, `arrival_time`) **before** it reaches the platform. In software, this is a small function in the ambulance producer. The exchange never has to understand two formats.

### 6. Routing diagram

```mermaid
flowchart LR
    subgraph Producers["Arrival ramps (producers)"]
        L["Left ramp, gentle<br/>reception.py"]
        R["Right ramp, steep<br/>ambulance.py"]
        A["Post-it adapter<br/>legacy format -> standard JSON"]
        R --> A
    end

    X{{"Sorting platform<br/>Exchange: hospital.triage<br/>type = direct"}}

    L -- "routing key: standard" --> X
    A -- "routing key: emergency" --> X

    X -- "binding: emergency" --> QE[["Corridor<br/>Queue: room.emergency"]]
    X -- "binding: standard" --> QS[["Corridor<br/>Queue: room.standard"]]

    QE --> DE(("Playmobil doctor<br/>medecin.py (emergency)"))
    QS --> DS(("Playmobil doctor<br/>medecin.py (standard)"))
```

ASCII version (for the report, if Mermaid is not rendered):

```
 LEFT RAMP (standard)                RIGHT RAMP (ambulance, steep)
   reception.py                         ambulance.py
        |                                   |
        |                             [ Post-it adapter ]
        | key=standard                      | key=emergency
        v                                   v
   +-------------------------------------------------+
   |   SORTING PLATFORM  = exchange "hospital.triage" |
   |   type: direct   (nurse = bindings)              |
   +-------------------------------------------------+
        | binding "standard"           | binding "emergency"
        v                              v
   [o o o o o o]                   [o]
   queue room.standard             queue room.emergency
        |                              |
        v                              v
   ARCH 1: Playmobil               ARCH 2: Playmobil
   medecin.py                      medecin.py
```

### 7. Summary of decisions

1. Producers publish **only to the exchange** `hospital.triage`, with a routing key. They never publish to a queue.
2. **Direct exchange** with two keys: `emergency`, `standard`.
3. **Two queues, one per room**, linked by **bindings** declared on the consumer/setup side.
4. The **adapter** lives in the ambulance producer.
5. Extending the hospital means adding **a queue and a binding**. Producers are untouched.

**Open point for the team:** in the photo the Post-it seems close to the **left** ramp's junction. The assignment places the adapter in the 90° turn of the **ambulance** ramp. Please check that its position in the model is consistent with the right ramp being the ambulance one.

---

## Entry 4: Mission 1, first pika implementation (topology + producers)

**Phase / Mission:** Phase 6, Mission 1 (implementation)

**Prompt (written in EN):**
> I agree with your proposed Direct Exchange architecture. It reflects our physical model well, since we currently have two examination rooms and two clearly separated patient flows.
>
> Now I would like to translate this design into a first working Python implementation using pika.
>
> Just as we built the central platform and the waiting corridors before placing the Playmobil doctors in the physical model, I would like to configure the communication infrastructure before implementing the workers.
>
> Keep the naming conventions we established:
> - Exchange: hospital.triage
> - Routing keys: standard and emergency
> - Queues: room.standard and room.emergency
> - Producers: reception.py and ambulance.py
>
> The ambulance producer should also include a simple adapter representing our folded Post-it, converting a simulated legacy patient format into the common hospital JSON format before publishing.
>
> Help me implement this first version in our project. Keep the code simple and explain the purpose of each file and the important pika operations.
>
> The producers should remain independent of the destination queues. Organize the topology configuration separately so that we can modify the waiting rooms without changing the existing producers.
>
> Finally, show me how to send a few sample patients and verify that each one reaches the correct waiting queue using the RabbitMQ Management Interface.
>
> For now, do not implement persistence, advanced worker management, message quarantine or monitoring. We will introduce these features progressively in the following missions.
>
> Document this implementation step in our Prompt Log, including the design decisions and the validation procedure. Do not claim that a test succeeded unless it was actually executed and verified.

**Response:**

### Files created (folder `hospital/`)

| File | Physical equivalent | Purpose |
|---|---|---|
| `docker-compose.yml` | The table | One RabbitMQ node (`rabbitmq:4-management`), AMQP port 5672 and Management UI port 15672. |
| `requirements.txt` | n/a | `pika>=1.3,<2` |
| `hospital_common.py` | The address of the platform | Connection helper, the exchange name, and a passive check that the platform exists. **Contains no queue names.** |
| `setup_topology.py` | Building the platform, the corridors and teaching the nurse | Declares the exchange, the 2 queues and the 2 bindings. Waiting rooms are a single dictionary `WAITING_ROOMS`. |
| `reception.py` | Left ramp (gentle) | Publishes standard patients with routing key `standard`. |
| `ambulance.py` | Right ramp (steep) + Post-it | `post_it_adapter()` converts the legacy text `AMB-42\|DUPONT JEAN\|CARDIAC ARREST\|1432` into the common JSON, then publishes with key `emergency`. |

Common hospital JSON format:
```json
{"patient_id": "9a264a8f", "name": "Jean Dupont", "complaint": "cardiac arrest",
 "severity": "emergency", "source": "ambulance:AMB-42", "arrival_time": "2026-12-02T14:32:00+00:00"}
```

### Important pika operations

| Operation | Where | Meaning |
|---|---|---|
| `pika.BlockingConnection(ConnectionParameters(host))` | `hospital_common.connect` | Opens a TCP connection to the broker. A *channel* (`connection.channel()`) is a light virtual connection inside it, used for all commands. |
| `exchange_declare(exchange, exchange_type="direct")` | `setup_topology` | Builds the sorting platform. `direct` means an exact match between the routing key and the binding key. |
| `exchange_declare(exchange, passive=True)` | producers | **Checks** that the platform exists without creating it. If it does not exist, the broker returns 404 and the producer stops with a clear message. |
| `queue_declare(queue)` | `setup_topology` | Builds a corridor. Idempotent: running it again with the same settings changes nothing. |
| `queue_bind(queue, exchange, routing_key)` | `setup_topology` | The nurse's rule: "key X goes to corridor Y". |
| `basic_publish(exchange, routing_key, body, properties)` | producers | Drops the marble on the platform. **No queue name is given**: the exchange decides. |

### Design decisions

1. **Topology is separated from producers.** Only `setup_topology.py` knows the queue names. Adding a room means editing `WAITING_ROOMS` and re-running the script; the producers are untouched.
2. **Producers do not create the exchange; they only check it (passive declare).** The exchange definition (its type, later its durability) then exists in only one place. If producers declared it with different settings, the broker would reject the call with `PRECONDITION_FAILED`.
3. **Routing key = `severity` field.** The label on the marble and the field in the message stay consistent.
4. **`durable=False` is written explicitly.** Persistence is Mission 2. In Mission 2 the queues must be **deleted and redeclared** as durable, because RabbitMQ refuses to redeclare an existing queue with different settings.
5. **No consumer yet.** Messages simply wait in the queues (the corridors fill up), which makes them easy to inspect in the Management UI.
6. **Out of scope (deliberately):** persistence, `prefetch`/`ack`, DLX, monitoring, unroutable-message handling (`mandatory` / alternate exchange).

### Validation procedure

```powershell
cd hospital
docker compose up -d                       # start RabbitMQ (Docker Desktop must be running)
python -m venv .venv; .\.venv\Scripts\activate; pip install -r requirements.txt
python setup_topology.py                   # build the platform, corridors, bindings
python reception.py                        # 3 standard patients
python ambulance.py                        # 2 emergency patients (via the Post-it adapter)
```

In the Management UI (http://localhost:15672, `guest` / `guest`):
1. **Exchanges > `hospital.triage`**: type `direct`; the *Bindings* section shows `standard -> room.standard` and `emergency -> room.emergency`.
2. **Queues**: expected `room.standard` = **3** Ready, `room.emergency` = **2** Ready.
3. **Queues > room.emergency > Get messages** (Ack mode: *Nack message requeue true*, so the messages stay in the queue): the payload must show the adapted JSON (`"source": "ambulance:AMB-42"`, `"severity": "emergency"`).
4. Optional negative test, showing that the producer does not depend on the topology: stop, run `python reception.py` **before** `setup_topology.py` on a fresh broker; expected message: `Exchange 'hospital.triage' not found. Run setup_topology.py first.`

CLI alternative: `docker exec hospital-rabbitmq rabbitmqctl list_queues name messages` and `... rabbitmqctl list_bindings`.

### Verification status (honest)

| Check | Status |
|---|---|
| `pika` 1.5.0 installed in `hospital/.venv` | **Executed, OK** |
| All 4 Python files compile (`py_compile`) | **Executed, OK** |
| `post_it_adapter()` converts the legacy sample into the expected JSON (output above) | **Executed, OK** |
| Broker tests (topology creation, routing to the correct queues, Management UI) | **NOT executed yet.** Docker is installed but the Docker Desktop daemon was not running. To be done by the team; screenshots go in the report. |

---

## Entry 5: Mission 1, experimental validation (run 1: FAILED)

**Phase / Mission:** Phase 6, Mission 1 (validation)

**Prompt (written in EN):**
> Before moving to Mission 2, I would like to validate our current implementation experimentally.
>
> Docker Desktop is now running. Please execute the validation procedure you previously proposed for Mission 1.
>
> Verify that standard and emergency patients reach their respective waiting queues and that the ambulance adapter produces the expected JSON format.
>
> Show me which results I should capture in the RabbitMQ Management Interface for the report.
>
> If something fails, explain the reason before modifying the implementation. Record the actual experimental results in our Prompt Log.

**Environment:** Docker Desktop, image `rabbitmq:4-management`, broker version **RabbitMQ 4.4.1**, pika 1.5.0, Python 3.14.2, Windows 11. Fresh container (no prior state).

### Actual results (executed 2026-12-02)

| Step | Command | Result |
|---|---|---|
| 0 | `docker compose up -d` + `rabbitmq-diagnostics check_port_connectivity` | **OK**: ports 5672, 15672, 15692, 25672 reachable. |
| 1 | Negative test: `python reception.py` **before** the topology exists | **OK (expected failure)**: `Exchange 'hospital.triage' not found. Run setup_topology.py first.`, exit code 1. |
| 2 | `python setup_topology.py` | **FAILED.** The exchange was created, then the first `queue_declare` was refused: `ConnectionClosedByBroker: (541, 'INTERNAL_ERROR - Feature transient_nonexcl_queues is deprecated. By default, this feature is not permitted anymore...')` |
| 3 | `python reception.py` | The script printed "sent" for 3 patients (Alice Martin, Bruno Petit, Chloe Bernard). |
| 4 | `python ambulance.py` | The script printed "sent" for 2 patients. Adapter console output was correct: `AMB-42\|DUPONT JEAN\|CARDIAC ARREST\|1432 -> Jean Dupont`, `AMB-17\|LEROY MARIE\|SEVERE BURNS\|1440 -> Marie Leroy`. |
| 5 | Broker inspection (Management HTTP API) | Exchange `hospital.triage`: type `direct`, durable `false`, **publish_in = 5, publish_out = none**. **Queues: none. Bindings: none.** |
| 6 | `rabbitmqctl list_deprecated_features` | `transient_nonexcl_queues`, phase **`denied_by_default`**, state **`denied`**. |

**Conclusion of run 1:** the patients did **not** reach any waiting queue. All 5 messages were **silently dropped** by the exchange.

### Root-cause analysis

1. **Why the queues were refused.** In Mission 1 we declared the queues with `durable=False` on purpose, so that persistence could be added in Mission 2. That is a *transient, non-exclusive* queue. RabbitMQ deprecated this kind of queue in 3.13, and **in RabbitMQ 4.x it is denied by default**. Transient queues are only allowed if they are *exclusive* (tied to one connection), which is useless for a waiting room that must outlive the setup script. My Entry 4 design did not account for this change in the broker version. This is a design error on the AI side, discovered only through the experiment.
2. **Why the producers still said "sent".** The exchange had been created before the failure, so the producers' passive check passed. `basic_publish` without publisher confirms or `mandatory=True` is "fire and forget": the producer is never told that **no binding matched**. Physically: the platform existed, but no corridor and no nurse's rule did, so the marbles rolled off the table and nobody noticed. This is exactly the "unroutable patient" risk mentioned in Entry 3.
3. **What the adapter result means.** The adapter itself works (console output, and the offline JSON test in Entry 4), but the JSON could not be inspected *inside a queue* because no queue existed.

### Fix options (proposed to the team before modifying the code)

| Option | Change | Pros | Cons |
|---|---|---|---|
| **A (recommended)** | Declare the queues (and the exchange) `durable=True` now; keep the **messages transient** (no `delivery_mode=2`). | Follows RabbitMQ 4 best practice. Mission 2 keeps its meaning: after a broker restart the corridors survive but are **empty**, and `delivery_mode=2` fixes that. | Part of Mission 2 (queue durability) is introduced early. |
| B | Keep the code; re-enable the deprecated feature in the broker config (`deprecated_features.permit.transient_nonexcl_queues = true`). | No code change. | Relies on a deprecated feature that will be removed; bad practice to show in a report. |
| C | Pin the image to `rabbitmq:3.13-management`. | No code change. | 3.13 is out of support; we would be teaching outdated behaviour. |

Optional improvement (separate decision): enable publisher confirms plus `mandatory=True` in the producers, so an unroutable patient raises an error instead of disappearing silently.

**Status:** waiting for the team's decision; the implementation has not been modified yet.

---

## Entry 6: Mission 1, fix and validation (run 2: PASSED)

**Phase / Mission:** Phase 6, Mission 1 (fix + validation)

**Team decision (answers to the questions in Entry 5):**
- Fix: **Option A**, durable exchange and queues now; messages stay transient.
- Detection: **yes**, add publisher confirms + `mandatory=True` to the producers.

### Code changes

| File | Change |
|---|---|
| `setup_topology.py` | `exchange_declare(..., durable=True)` and `queue_declare(..., durable=True)`, with comments explaining the RabbitMQ 4.x constraint. Messages are still transient (no `delivery_mode=2`): left for Mission 2. |
| `reception.py`, `ambulance.py` | `channel.confirm_delivery()` once after opening the channel; `basic_publish(..., mandatory=True)` wrapped in `try / except pika.exceptions.UnroutableError`. |

New pika concepts:
- **`confirm_delivery()`** (publisher confirms): with a `BlockingConnection`, every `basic_publish` now waits for the broker's answer. A rejected message raises `NackError`.
- **`mandatory=True`**: if the exchange finds no matching binding, the broker **returns** the message to the producer instead of dropping it. With confirms enabled, pika raises **`UnroutableError`**.

Producers still contain **no queue names**: decoupling is preserved.

### Actual results (executed 2026-12-02, RabbitMQ 4.4.1)

| Step | Action | Result |
|---|---|---|
| A | **Detection test**: run `reception.py` against the run-1 state (exchange exists, no queues) | **OK**: all 3 patients reported `UNROUTABLE ... no waiting room for key 'standard'`. The silent loss from run 1 is now visible. |
| B | Delete the old non-durable exchange (HTTP API `DELETE /api/exchanges/%2F/hospital.triage`) | **OK**: HTTP 204. Needed because RabbitMQ refuses to redeclare an exchange with different settings. |
| C | `python setup_topology.py` | **OK**: `hospital.triage --[standard]--> room.standard`, `hospital.triage --[emergency]--> room.emergency` |
| D | `python reception.py` | **OK**: 3 patients sent and confirmed (Alice Martin, Bruno Petit, Chloe Bernard). |
| E | `python ambulance.py` | **OK**: 2 patients sent and confirmed (Jean Dupont, Marie Leroy). |
| F | Exchange check | `hospital.triage`, type `direct`, durable `true` |
| G | Bindings check | `emergency -> room.emergency`, `standard -> room.standard` |
| H | Queue check | `room.standard`: classic, durable, **3 ready**. `room.emergency`: classic, durable, **2 ready**. 0 unacked. |
| I | Message content (Get messages, requeue mode) | See below. Messages were requeued: counts unchanged after inspection (3 / 2). |

Payloads read from the queues:

`room.standard` (routing key `standard`), in arrival order, so FIFO is preserved:
```json
{"patient_id": "e0156ef4", "name": "Alice Martin", "complaint": "sprained ankle", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T14:16:26.415062+00:00"}
{"patient_id": "fc287be7", "name": "Bruno Petit", "complaint": "mild fever", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T14:16:26.415811+00:00"}
{"patient_id": "d64d6bc2", "name": "Chloe Bernard", "complaint": "small cut on the hand", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T14:16:26.416218+00:00"}
```
`room.emergency` (routing key `emergency`), the output of the Post-it adapter:
```json
{"patient_id": "96595c18", "name": "Jean Dupont", "complaint": "cardiac arrest", "severity": "emergency", "source": "ambulance:AMB-42", "arrival_time": "2026-12-02T14:32:00+00:00"}
{"patient_id": "797472fe", "name": "Marie Leroy", "complaint": "severe burns", "severity": "emergency", "source": "ambulance:AMB-17", "arrival_time": "2026-12-02T14:40:00+00:00"}
```

**Conclusion:** standard patients reach only `room.standard`, emergency patients reach only `room.emergency`, and the ambulance legacy text is converted into the common JSON format. **Mission 1 validated experimentally.**

### Observations kept for later missions
- `delivery_mode` is **absent** on all messages (transient). This is the baseline for **Mission 2**: a broker restart should keep the queues but lose these 5 patients, until `delivery_mode=2` is added.
- Port **15692** (Prometheus endpoint) is already open on the broker: useful for **Mission 5**.
- Known limitation: the adapter interprets the legacy `HHMM` time as UTC, while reception uses the real UTC clock. Harmless for routing, but the two time references are not strictly comparable. Could be fixed later if latency metrics (Mission 5) depend on it.

### Screenshots to capture for the report (Management UI, http://localhost:15672)
1. **Overview** tab: RabbitMQ version 4.4.1, node running.
2. **Exchanges > hospital.triage**: type `direct`, *Features: D* (durable), and the **Bindings** table with both rules.
3. **Queues** tab: `room.standard` = 3 Ready, `room.emergency` = 2 Ready.
4. **Queues > room.emergency > Get messages** (Ack mode: *Nack message requeue true*, Messages: 2): adapted JSON with `"source": "ambulance:AMB-xx"`.
5. **Queues > room.standard > Get messages**: the 3 standard patients, in arrival order.
6. Terminal: run-1 error (`transient_nonexcl_queues`) and the run-2 `UNROUTABLE` detection test, as evidence of the failure and fix cycle.

---

## Entry 7: Mission 2, persistence investigation and baseline crash experiment

**Phase / Mission:** Phase 6, Mission 2 (baseline investigation; configuration proposed, not implemented)

**Prompt (written in EN, exact text):**
> Now that we have completed and validated Mission 1, I would like to continue with Mission 2: Fault Tolerance (The Reinforced Ark), following the requirements of Phase 6 in the assignment.
>
>
>
> Refer to the previously attached picture of our physical Kapla hospital. During the physical experiment, we reinforced the examination rooms by interlocking the wooden blocks so that the structure could withstand a sudden blow to the table.
>
>
>
> However, even if the hospital structure survives the earthquake, we also need to ensure that the patients waiting inside the corridors do not disappear.
>
>
>
> In our software implementation, imagine that RabbitMQ suddenly loses power while several patients are waiting to be treated. When the server restarts, I want the same patients to remain in their respective waiting rooms without requiring the reception or ambulance producers to send them again.
>
>
>
> During Mission 1, we already configured durable queues and an exchange because of a compatibility issue with our RabbitMQ version. We also introduced publisher confirms and mandatory publishing. Nevertheless, our patient messages are not yet explicitly configured for persistence.
>
>
>
> Based on our existing implementation, I would like to investigate the following questions:
>
> - What happens to our exchange, waiting queues and patient messages after an abrupt RabbitMQ shutdown and restart?
> - Why is preserving the waiting rooms not necessarily sufficient to preserve the patients inside them?
> - What exact RabbitMQ and Python pika settings are required to ensure that patient messages are stored persistently on the hard drive?
> - How do publisher confirms contribute to message reliability?
> - Does our current Docker configuration preserve RabbitMQ's stored data?
> - What is the difference between message persistence and the infrastructure redundancy represented by our reinforced Kapla structure?
>
> Before implementing any changes, perform a baseline experiment using our existing hospital architecture and its test messages.
>
>
>
> Record the number of patients waiting in each queue before the shutdown. Simulate an abrupt broker failure, restart the same RabbitMQ container without deleting its stored data, and observe whether the exchange, queues and messages survive.
>
>
>
> Do not automatically republish the patients or recreate the topology before inspecting the results, as this would invalidate the experiment.
>
>
>
> Explain the observed behaviour and propose the minimum configuration changes required to satisfy Mission 2.
>
>
>
> Keep the investigation focused on message persistence. Do not implement a multi-node cluster, worker management, message quarantine or monitoring yet.
>
>
>
> Regarding documentation, inspect the two existing Markdown files used for our AI investigation:
>
> - Append this exact prompt to the Markdown file containing our submitted prompts.
> - Append this exact prompt, your actual response, the technical explanations and the observed experimental results to the Markdown file containing the complete Prompt Log.
>
> Follow the existing structure, formatting and entry numbering. Preserve all previous entries and do not create duplicate documentation files.
>
>
>
> Clearly distinguish expected results from experimentally verified results. If an experiment cannot be executed, document the reason instead of inventing an outcome.

**Response (actual response):**

The baseline experiment **passed as a demonstration of message loss**. In the separate test container you authorized, using the unchanged hospital code:

| Item | Before crash | After restart |
|---|---:|---:|
| `room.standard` patients | 3 | 0 |
| `room.emergency` patients | 2 | 0 |
| Durable exchange, queues and both bindings | Present | Present |

I used `docker kill --signal=KILL`, then restarted **the same container with the same data volume**. No topology setup or publishing occurred after restart. These are experimentally verified results; the original Mission 1 container was unavailable.

The waiting rooms survived because they were durable. The patients disappeared because their messages lacked persistence. Durable queues do not make every message persistent. [RabbitMQ queue durability](https://www.rabbitmq.com/docs/queues#durability)

The minimum proposed change is to use this in **both producers**:

```python
properties=pika.BasicProperties(
    content_type="application/json",
    delivery_mode=2,
),
```

Keep the existing `durable=True` declarations, `channel.confirm_delivery()` and `mandatory=True`. Confirms acknowledge broker acceptance; with persistent messages in durable queues, they cover persistence. Mandatory publishing detects missing routes. Neither proves that a doctor treated the patient. [Publisher confirms](https://www.rabbitmq.com/docs/confirms)

The Docker image provides an anonymous data volume, which survived this same-container restart. For predictable container replacement, I propose an explicit volume at `/var/lib/rabbitmq` and a stable hostname; the log includes the exact YAML. [Docker volumes](https://docs.docker.com/engine/storage/volumes/), [RabbitMQ image](https://hub.docker.com/_/rabbitmq)

Persistence enables recovery after downtime; infrastructure redundancy enables continued service when a node fails. This single-node experiment tests a broker process crash, **not physical host power loss**. Classic queues have storage-flush limitations, so this is not an absolute hardware power-loss guarantee. [RabbitMQ storage details](https://www.rabbitmq.com/blog/2025/01/17/how-are-the-messages-stored)

I appended your exact prompt as **prompt 2** in [prompts.md](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/prompts.md) and the response, evidence and configuration proposal as **Entry 7** in [prompt_log.md](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/prompt_log.md). Previous entries are preserved. Implementation files remain unchanged; persistent-message survival is **not yet tested**.

The test broker remains available at [localhost:15673](http://localhost:15673), with its empty queues intact.

### Actual environment and experiment scope

Executed on **2026-12-02**, local timezone **Europe/Paris**. This entry used **OpenAI Codex**; the AI attribution at the top describes the earlier entries.

The original Mission 1 environment could not be resumed here:
- `docker ps -a` in the active `desktop-linux` context showed only `rabbitmq` (`12552e940766`), RabbitMQ **4.4.1**.
- Its only virtual host was `/`; its only queue was `tasks_grpc`, with 0 ready messages, 0 unacknowledged messages and 0 consumers. It had no hospital exchange or hospital queues. An absent queue is **not a measured zero-patient hospital queue**.
- `docker inspect hospital-rabbitmq` returned `error: no such object: hospital-rabbitmq`.
- The other local context, `default`, could not connect because `/var/run/docker.sock` did not exist.
- Entry 6's 3/2 counts and five IDs are historical evidence from its recorded Windows environment, not this experiment's initial state. The unrelated broker was not stopped or modified.

**Clarification actually asked:** “The Mission 1 container `hospital-rabbitmq` is absent locally. How should I proceed with the baseline experiment?”

**User's exact answer:** “Use a separate test container with the unchanged hospital code and sample patients.”

The authorized reproduction used:
- Container: `hospital-mission2-baseline`; hostname: `hospital-mission2-baseline`.
- Full container ID, identical before and after restart: `75618af811d956f203b7f76da62fbb88c8de515ea49fb0435abc4183983eafd1`.
- Locally available image: `rabbitmq:4-management`; image ID: `sha256:1c70aa901955dff9c3c86975cf77a9498a6e3448336a2e049dde888b44f9b977`; broker **4.4.1**.
- Python **3.14.4**, pika **1.5.0**, installed into a temporary virtual environment. The initial sandboxed install failed due to network access; the permitted retry succeeded.
- Loopback host ports **5673** (AMQP) and **15673** (Management), avoiding the unrelated broker's ports.
- Anonymous Docker volume mounted at `/var/lib/rabbitmq`: `ce2296027fddf44f28a8a555127e6fc7619dcaf3eb4046e5d201c65417245d63`, verified identical before and after.
- No consumers, policies added by this experiment, or workers.

A temporary harness imported the unchanged project modules and changed only their connection endpoint in memory to `127.0.0.1:5673`. It called `setup_topology.main()`, `reception.main()` and `ambulance.main()` **once, before the crash**. The source files and message properties were not edited. This is a new baseline using the same sample fixtures, not a recovery of Entry 6's original patients.

### Expected results, stated separately

For these durable **classic** queues with transient patient messages, the documented expectation was: exchange, queues and durable-to-durable bindings remain; queued transient patients are discarded during recovery. If all five messages were instead published persistently and confirmed, the intended same-container process-crash result would be **3 standard / 2 emergency, with the same patient IDs**. The latter is a proposed follow-up, **not an executed result**.

### Experiment procedure and observed evidence

The isolated broker was created with:

```bash
docker run -d --name hospital-mission2-baseline \
  --hostname hospital-mission2-baseline \
  --label tp-kaplas.experiment=mission2-baseline \
  -p 127.0.0.1:5673:5672 -p 127.0.0.1:15673:15672 \
  rabbitmq:4-management
```

Initial readiness checking briefly reported that RabbitMQ had not fully booted. A later `rabbitmq-diagnostics -q check_running` succeeded **before** setup/publishing.

The producer output confirmed these newly generated patients:

| Queue | Patient ID | Name | Properties observed before crash |
|---|---|---|---|
| room.standard | fb78bf1c | Alice Martin | content_type=application/json; delivery_mode absent |
| room.standard | 98822dab | Bruno Petit | content_type=application/json; delivery_mode absent |
| room.standard | 8cf0ac2d | Chloe Bernard | content_type=application/json; delivery_mode absent |
| room.emergency | f5694de5 | Jean Dupont | content_type=application/json; delivery_mode absent |
| room.emergency | 9a415795 | Marie Leroy | content_type=application/json; delivery_mode absent |

The pre-crash Management API snapshot was taken at **16:02:43 Europe/Paris** (`15:02:43.352927Z`). Message inspection used `POST /api/queues/%2F/<queue>/get` with `ackmode: "ack_requeue_true"`, requeueing all inspected patients. Some freshly started Management API statistics were absent, so queue counts were verified independently through `rabbitmqctl` after inspection.

Command:
```bash
docker exec hospital-mission2-baseline rabbitmqctl list_queues -p / \
  name type durable messages_ready messages_unacknowledged consumers
```

**Actual pre-crash output:**
```text
name            type     durable  messages_ready  messages_unacknowledged  consumers
room.emergency  classic  true     2               0                        0
room.standard   classic  true     3               0                        0
```

Both queues also had `exclusive=false`, `auto_delete=false`. The exchange was `hospital.triage`, `type=direct`, `durable=true`, `auto_delete=false`. Its two bindings were `standard -> room.standard` and `emergency -> room.emergency`.

**Actual crash/restart commands:**
```bash
docker kill --signal=KILL hospital-mission2-baseline
docker inspect hospital-mission2-baseline --format '{{json .Id}} {{json .State.Status}} exit={{.State.ExitCode}} finished={{.State.FinishedAt}}'
docker start hospital-mission2-baseline
docker exec hospital-mission2-baseline rabbitmqctl await_startup --timeout 45
```

Docker reported **exited**, **exit code 137**, finished at `2026-12-02T15:03:39.703319414Z` (**16:03:39 Europe/Paris**). This was an abrupt process termination, not a graceful broker stop. No `compose down`, container removal, volume removal, topology declaration or producer run occurred between the failure and the post-restart inspection.

The post-restart Management API snapshot was taken at **16:04:07 Europe/Paris** (`15:04:07.982686Z`). It directly inspected the exchange, its bindings, and both queues; message-get requests returned **empty arrays for both queues**.

**Actual post-restart output from the same queue-count command:**
```text
name            type     durable  messages_ready  messages_unacknowledged  consumers
room.emergency  classic  true     0               0                        0
room.standard   classic  true     0               0                        0
```

| Object | Expected after restart | Experimentally verified after restart |
|---|---|---|
| hospital.triage | Durable direct exchange survives | Present, direct, durable=true |
| room.standard | Durable queue survives | Present, classic, durable=true |
| room.emergency | Durable queue survives | Present, classic, durable=true |
| Both hospital bindings | Survive with durable endpoints | Both present with unchanged keys/destinations |
| Three standard transient patients | Lost on recovery | 3 -> 0; no messages returned |
| Two emergency transient patients | Lost on recovery | 2 -> 0; no messages returned |
| Container and stored-data mount | Reused | Same full container ID, hostname and volume |

**Interpretation:** confirmed delivery in Mission 1 did not make these transient messages persistent. Their disappearance cannot be attributed to removing the data volume, recreating the container, workers consuming them, or an inspection that acknowledged and removed them.

### Technical explanation and minimum proposed configuration

The photo shows the reinforced rooms and waiting corridors. The user's description supplies the successful physical blow test; a still photo alone cannot verify it. Keeping the room's definition does not retain its occupants: queue durability describes the queue, while the message property describes each patient's recovery requirements. Exchanges route messages; they are not patient storage.

**Existing topology settings to retain** (already implemented in `setup_topology.py`):

```python
channel.exchange_declare(
    exchange=EXCHANGE, exchange_type="direct", durable=True
)
channel.queue_declare(queue=queue, durable=True)
channel.queue_bind(queue=queue, exchange=EXCHANGE, routing_key=routing_key)
```

The existing defaults `exclusive=False` and `auto_delete=False` are suitable. Both queues are already durable, so **no deletion/redeclaration is needed**. Historical Entry 4's planned migration does not apply after the Mission 1 fix.

**Only required producer edit for the assignment's persistence step:** in both `reception.py` and `ambulance.py`, add `delivery_mode=2` to the existing `pika.BasicProperties`. Keep publishing to the exchange with the existing severity routing key, confirms and `mandatory=True`. No queue names need to enter the producers. This property applies to newly published messages; it cannot retroactively protect or restore the five lost patients. The integer 2 is the persistent delivery mode. [Pika delivery modes](https://pika.github.io/pika/latest/modules/delivery_mode/)

With Pika's blocking channel, confirms make publishing wait for the broker's result. `UnroutableError` exposes returned mandatory messages; `NackError` exposes broker rejection. A lost connection before a confirm gives an **unknown outcome**, not proof of loss. Retrying such a message may duplicate it; automatic replay was not added. The existing handlers and confirms were left unchanged. [Pika BlockingChannel](https://pika.github.io/pika/latest/modules/adapters/blocking/)

“Transient” should not be simplified to “never touches disk.” Modern classic queues can write transient data to disk, yet that does not make it recoverable persistent data. Also, a container SIGKILL leaves the host OS and its storage caches running. RabbitMQ's storage explanation notes that classic queues do not perform `fsync` before publisher confirms. Consequently this experiment cannot certify survival of a literal machine power cut. The proposed changes meet Mission 2's stated queue/message settings and target broker restart recovery; they are not a guarantee against every storage failure.

**Docker proposal (not applied):**

The project Compose file specifies no explicit volume or hostname. The locally inspected image declares a volume at `/var/lib/rabbitmq`; Docker supplied an anonymous volume in the experiment. Thus “no volumes section means all data disappears on restart” would be false. The same container retained its storage.

For a future fresh deployment, this complete Compose configuration would make the storage association explicit:

```yaml
services:
  rabbitmq:
    image: rabbitmq:4-management
    container_name: hospital-rabbitmq
    hostname: hospital-rabbitmq
    ports:
      - "5672:5672"
      - "15672:15672"
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq

volumes:
  rabbitmq_data:
```

This is an operational improvement for container replacement, **not a prerequisite for the same-container experiment**. RabbitMQ's default node name depends on its hostname. A named volume plus stable hostname helps a replacement node find the same data. Anonymous volumes can remain after removal without being automatically reused by a new container. Do not apply this snippet over existing data without planning reuse/migration: a new empty volume or changed node name can make the broker appear empty. `docker compose down -v` would remove the named volume. A volume is neither a backup nor replication.

**Persistence versus reinforcement:** persistence preserves waiting patients for recovery after a node restarts; it does not keep a single broker available while stopped or recover a destroyed disk. The assignment's interlocked Kapla structure represents resilience/redundancy. Actual message redundancy would require replication, not merely several independent brokers. No cluster or quorum-queue migration was implemented here.

### Validation status and next experiment

- **Verified:** unchanged-code baseline, five transient sample patients, abrupt kill, same container/data volume restart, topology survives and all five patients disappear.
- **Not executed:** publishing with `delivery_mode=2`, persistent-patient survival, host power loss, container replacement/data migration, redundancy/failover.
- **Proposed follow-up:** after the two producer edits, send a new five-patient batch once, verify `delivery_mode=2`, record IDs and 3/2 counts, wait for confirms, repeat SIGKILL/start, and inspect topology, counts and IDs before any republishing. Expected: the same new IDs remain in their original queues. Do not label Mission 2 persistence validated until this succeeds.
- **Repository scope:** only the existing `prompts.md` and `prompt_log.md` were appended. No application, Compose, worker, quarantine or monitoring changes were made.
- **Evidence available for screenshots now:** `http://localhost:15673` (guest/guest), exchange and bindings still present, both queues empty. Before-crash evidence above was captured through the API and CLI; no before-crash UI screenshot was taken. Do not present a newly refilled queue as the original pre-crash screenshot.
- The separate baseline container and its volume remain intact for inspection. The unrelated `rabbitmq` container remains running.

---

## Entry 8: Mission 2, persistence implementation and crash validation (PASSED)

**Phase / Mission:** Phase 6, Mission 2 (implementation + validation)

**Prompt (written in EN, exact text):**
> Based on your previous investigation and the results of our baseline experiment, I would now like to implement the persistence mechanism required for Mission 2: Fault Tolerance.
>
>
>
> Returning to our physical Kapla hospital, reinforcing the examination rooms protects the structure itself. However, our software architecture must also protect the patients waiting inside those rooms.
>
>
>
> Our objective is to ensure that when RabbitMQ experiences an abrupt shutdown and restarts, the previously published patients remain available in their respective waiting queues.
>
>
>
> Implement the minimal changes identified during our previous investigation.
>
>
>
> Keep our existing architecture and naming conventions:
>
> - Exchange: hospital.triage
> - Queues: room.standard and room.emergency
> - Routing keys: standard and emergency
> - Producers: reception.py and ambulance.py
> - Topology configuration: setup_topology.py
> - Shared connection configuration: hospital_common.py
>
> Preserve the decoupling mechanism, the Post-it adapter, publisher confirms and mandatory publishing implemented during Mission 1.
>
>
>
> Inspect the existing Python and Docker configuration files before modifying them. Update only the components that require changes to achieve persistence.
>
>
>
> For each modification, explain:
>
> - What configuration or Python instruction was changed.
> - Why this modification is necessary.
> - Which part of the physical hospital it represents.
> - What would happen if this configuration were missing.
>
> Once the implementation is complete, repeat the persistence experiment under controlled conditions:
>
> 1. Start with a known number of messages in each waiting queue.
> 2. Publish three standard patients and two emergency patients using the updated producers.
> 3. Record their identifiers and verify that RabbitMQ has confirmed their publication.
> 4. Record the number of messages in each queue.
> 5. Simulate an abrupt RabbitMQ shutdown.
> 6. Restart the same broker using its existing persistent storage.
> 7. Inspect the queues before running any producer or topology setup script again.
> 8. Verify that the same five patients, with their original identifiers and payloads, are still present in their respective queues.
>
> Compare the actual results with those obtained before implementing persistence.
>
>
>
> Explain whether the experiment demonstrates message persistence, high availability, or both. Also identify the limitations of our current single-node architecture and clarify whether persistence guarantees protection against every possible failure.
>
>
>
> Show me which terminal outputs and RabbitMQ Management Interface screenshots I should include as evidence in the report.
>
>
>
> Finally, update our two existing Markdown documentation files:
>
> - Append this exact prompt to the file containing the prompts submitted to the AI.
> - Append this exact prompt and your actual response to the complete Prompt Log, including the implementation decisions, relevant code changes, experimental procedure, observed results and conclusions.
>
> Maintain the existing documentation structure and chronological numbering. Do not modify previous entries or invent experimental results.
>
>
>
> Keep the implementation limited to Mission 2. We will introduce consumer acknowledgements, load balancing, quarantine and observability in the following missions.

**Response (actual response):**

Implemented and experimentally validated Mission 2 persistence.

Both [reception.py](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/hospital/reception.py) and [ambulance.py](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/hospital/ambulance.py) now publish with:

```python
properties=pika.BasicProperties(
    content_type="application/json",
    delivery_mode=2,
),
```

This protects the patients waiting inside the durable rooms. Without it, the rooms can survive while their transient patients disappear, as the baseline demonstrated. Both producers need the setting so both patient flows receive persistence. [RabbitMQ queue durability](https://www.rabbitmq.com/docs/queues#durability)

I corrected the outdated comment in `setup_topology.py`. Its existing durable declarations, the shared connection configuration, adapter, routing, publisher confirms and mandatory publishing remain intact. Docker configuration needed no change for this test: its existing data volume was retained.

**Verified results:**

| Experiment | Standard: before → after | Emergency: before → after |
|---|---:|---:|
| Baseline, transient messages | 3 → 0 | 2 → 0 |
| Updated, persistent messages | **3 → 3** | **2 → 2** |

The updated run started with empty queues. All five publications received broker confirms. After `SIGKILL` and restart of the same container and volume, I verified these IDs and their **exact original JSON payloads**, properties and routes:

- Standard: `e81e714f`, `3a45cd69`, `0e236782`.
- Emergency: `2399ce7c`, `8150767c`.

No producer or topology setup script ran after restart. Inspected messages were requeued; all five remain available.

This demonstrates **message persistence under the tested broker crash**, not high availability. The single node remains unavailable during downtime. Persistence does not protect against every failure, including disk loss, deleted storage or all physical power-loss scenarios. Classic queues have flush limitations; a container kill does not remove power from the host or its storage caches. [RabbitMQ storage details](https://www.rabbitmq.com/blog/2025/01/17/how-are-the-messages-stored)

For the report, include:

- Terminal evidence: five confirms, pre/post queue counts, `SIGKILL` with exit 137, identical container/volume identity, and successful payload comparisons.
- Management UI at [localhost:15673](http://localhost:15673): queues showing **3/2 Ready and 0 Unacked**, durable exchange/queues and bindings, and each queue's **Get messages** results showing the IDs, JSON and `delivery_mode: 2`. Select **Nack message requeue true**.
- Label current screenshots **after restart**. Before-crash evidence was recorded through CLI/API; I did not capture a before-crash UI screenshot.

Your exact prompt is appended as **prompt 3** in [prompts.md](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/prompts.md). **Entry 8** in [prompt_log.md](/home/jvaraujocosta/Documents/ilsd/CALC/TP_Kaplas/tp-kaplas/prompt_log.md) contains this response, implementation details, complete patient payloads, procedure and observed results. Previous entries are preserved. Python compilation and the live persistence experiment passed.

### Inspection and implementation decisions

Inspected `reception.py`, `ambulance.py`, `setup_topology.py`, `hospital_common.py`, and `docker-compose.yml` before editing. The prior baseline container was still running, both hospital queues were empty, and their durable topology remained present.

| Component | Change or retained setting | Why / physical equivalent | If missing |
|---|---|---|---|
| reception.py | Added `delivery_mode=2` to existing `pika.BasicProperties` | Makes each standard patient persistent: preserving occupants of the standard corridor | Standard messages remain transient and are discarded during recovery |
| ambulance.py | Added the same property after the existing adapter | Preserves emergency patients after the folded Post-it converts their format | Emergency messages remain transient even if reception patients are persistent |
| setup_topology.py | Comment only: replaced the obsolete claim that patients are still transient | Explains the distinction between the lasting corridor and its persistent occupants | A stale comment misdescribes the implementation; correcting it has no runtime effect |
| Topology declarations | Kept `durable=True` for exchange and both queues; bindings unchanged | Preserves sorting platform, waiting rooms and routing rules | Non-durable topology does not provide equivalent restart recovery |
| Publisher confirms | Kept `channel.confirm_delivery()` | Broker receipt to the arrival ramp; producer waits for acceptance | A successful local send alone would not establish broker confirmation |
| Mandatory publishing | Kept `mandatory=True` | Detects a patient with no matching corridor | An unroutable message may disappear without a return to the producer |
| hospital_common.py | No change | Same shared platform address, no destination queue coupling | No additional connection setting is required for persistence |
| docker-compose.yml | No change | Existing image-provided storage is retained on this same-container restart | Removing/replacing storage would defeat recovery despite persistent message flags |

The only runtime changes are the two `delivery_mode=2` additions. Producers still publish only to `hospital.triage`, with `standard` / `emergency` routing keys; queue names remain in the topology configuration. The Post-it adapter and patient schema are unchanged. No queue deletion, migration or redeclaration was necessary.

An explicit named volume and stable hostname remain the optional replacement-container improvement described in Entry 7. The actual broker already had a stable hostname and retained its anonymous volume. Changing its storage association was unnecessary for this experiment and would introduce another variable. No Compose deployment or container replacement was performed.

### Controlled experiment: environment and method

**Executed:** 2026-12-02, Europe/Paris. **AI:** OpenAI Codex.

- RabbitMQ **4.4.1**, classic queues; pika **1.5.0**, Python **3.14.4**.
- Reused the separately authorized `hospital-mission2-baseline` container from Entry 7.
- Container ID before and after: `75618af811d956f203b7f76da62fbb88c8de515ea49fb0435abc4183983eafd1`.
- Hostname before and after: `hospital-mission2-baseline`.
- Volume before and after: `ce2296027fddf44f28a8a555127e6fc7619dcaf3eb4046e5d201c65417245d63`, mounted read/write at `/var/lib/rabbitmq`.
- AMQP endpoint `127.0.0.1:5673`; Management endpoint `http://localhost:15673`. The unrelated broker on 5672/15672 was not modified.

**Expected before running the crash:** persistent, confirmed patients in durable queues should survive restart of the same broker with intact storage. Target counts: standard 3 -> 3; emergency 2 -> 2, with unchanged IDs and bodies. This expectation was then checked rather than assumed.

**Initial counts, actually measured:**
```text
name            type     durable  messages_ready  messages_unacknowledged  consumers
room.emergency  classic  true     0               0                        0
room.standard   classic  true     0               0                        0
```

A temporary test harness used the real updated producer modules, overriding only the shared connection endpoint in memory to port 5673. Each producer's `main()` ran once with its existing default sample fixtures. **No topology setup ran at any point in this experiment**, because the topology already existed.

The harness observed real blocking publish calls: it asserted confirms were enabled, `mandatory=True`, and `delivery_mode=2`, called the original Pika `basic_publish`, and recorded success only after that call returned normally. The `[confirm]` lines below are harness annotations of those successful blocking confirmed publishes, not invented broker log lines. Pika waits for the broker's confirm and raises on nack or unroutable return in this mode. [Pika BlockingChannel](https://pika.github.io/pika/latest/modules/adapters/blocking/)

**Actual publication transcript:**
```text
[confirm] e81e714f key=standard delivery_mode=2 broker_ack=True
[reception] sent e81e714f Alice Martin -> key 'standard'
[confirm] 3a45cd69 key=standard delivery_mode=2 broker_ack=True
[reception] sent 3a45cd69 Bruno Petit -> key 'standard'
[confirm] 0e236782 key=standard delivery_mode=2 broker_ack=True
[reception] sent 0e236782 Chloe Bernard -> key 'standard'
[confirm] 2399ce7c key=emergency delivery_mode=2 broker_ack=True
[ambulance] 'AMB-42|DUPONT JEAN|CARDIAC ARREST|1432' -> 2399ce7c Jean Dupont -> key 'emergency'
[confirm] 8150767c key=emergency delivery_mode=2 broker_ack=True
[ambulance] 'AMB-17|LEROY MARIE|SEVERE BURNS|1440' -> 8150767c Marie Leroy -> key 'emergency'
Confirmed publications: 5/5. No topology setup was run.
```

The test stored the original published payload strings. It inspected the queues through the Management API with `POST /api/queues/%2F/<queue>/get`, `count=100`, `ackmode="ack_requeue_true"`, `encoding="auto"`. All inspected messages were requeued. This is inspection handling, not application worker acknowledgement code.

**Pre-crash snapshot:** `2026-12-02T15:09:55.182636Z` (**16:09:55 Europe/Paris**).
All five queued messages had exactly these properties:
```json
{"content_type": "application/json", "delivery_mode": 2}
```

The API payloads, exchange, routing key and properties matched the captured producer values. After requeueing, authoritative CLI counts were:

```text
name            type     durable  messages_ready  messages_unacknowledged  consumers
room.emergency  classic  true     2               0                        0
room.standard   classic  true     3               0                        0
```

**Abrupt shutdown and restart, actually executed:**
```bash
docker kill --signal=KILL hospital-mission2-baseline
docker inspect hospital-mission2-baseline --format '{{json .Id}} {{json .State.Status}} exit={{.State.ExitCode}} finished={{.State.FinishedAt}}'
docker start hospital-mission2-baseline
docker exec hospital-mission2-baseline rabbitmqctl await_startup --timeout 45
```

The stopped container reported:
```text
"75618af811d956f203b7f76da62fbb88c8de515ea49fb0435abc4183983eafd1" "exited" exit=137 finished=2026-12-02T15:10:38.391636561Z
```

The first `await_startup` invocation returned exit 69 because the Erlang node had not yet registered (`epmd reports: node 'rabbit' not running at all`). This was a real startup readiness race. The chained inspection commands therefore did not execute on that attempt. On the next readiness check:

```bash
docker exec hospital-mission2-baseline rabbitmq-diagnostics -q check_running
```

RabbitMQ reported `fully booted and running`; inspection then proceeded successfully. No setup, publishing, data deletion, or further restart was used to resolve the readiness race.

**Post-restart snapshot:** `2026-12-02T15:11:01.465369Z` (**16:11:01 Europe/Paris**). The queues were inspected before running any producer or topology setup. All fetched patients were requeued again.

### Actual recovered patients and payload verification

These are the original payload strings, also recovered after restart:

`room.standard`:
```json
{"patient_id": "e81e714f", "name": "Alice Martin", "complaint": "sprained ankle", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T15:09:54.914179+00:00"}
{"patient_id": "3a45cd69", "name": "Bruno Petit", "complaint": "mild fever", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T15:09:54.918534+00:00"}
{"patient_id": "0e236782", "name": "Chloe Bernard", "complaint": "small cut on the hand", "severity": "standard", "source": "reception", "arrival_time": "2026-12-02T15:09:54.921978+00:00"}
```

`room.emergency`:
```json
{"patient_id": "2399ce7c", "name": "Jean Dupont", "complaint": "cardiac arrest", "severity": "emergency", "source": "ambulance:AMB-42", "arrival_time": "2026-12-02T14:32:00+00:00"}
{"patient_id": "8150767c", "name": "Marie Leroy", "complaint": "severe burns", "severity": "emergency", "source": "ambulance:AMB-17", "arrival_time": "2026-12-02T14:40:00+00:00"}
```

The comparison indexed messages by patient ID and asserted:
1. Each queue had exactly its expected count, with the same ID set.
2. Every recovered payload string equalled both the pre-crash string and the original published string, preserving every field, including arrival time.
3. Properties, exchange and routing key also matched exactly.
4. Exchange name/type/durability, both bindings and queue name/type/durability/exclusive/auto-delete settings were unchanged.

Delivery-envelope metadata such as `redelivered` was not mistaken for part of the patient payload; requeueing/recovery can affect that flag.

**Actual comparison results:**
```text
PASS room.standard e81e714f exact payload/properties/route match
PASS room.standard 3a45cd69 exact payload/properties/route match
PASS room.standard 0e236782 exact payload/properties/route match
PASS room.standard before=3 after=3
PASS room.emergency 2399ce7c exact payload/properties/route match
PASS room.emergency 8150767c exact payload/properties/route match
PASS room.emergency before=2 after=2
PASS: 5/5 original patients recovered; topology unchanged.
```

After inspection/requeueing, the CLI independently confirmed:

```text
name            type     durable  messages_ready  messages_unacknowledged  consumers
room.emergency  classic  true     2               0                        0
room.standard   classic  true     3               0                        0
```

### Comparison, conclusions and limits

| Measured outcome | Entry 7 baseline (transient) | Entry 8 implementation (persistent) |
|---|---|---|
| Broker confirms received | Yes | Yes, 5/5 |
| Message delivery mode | Absent | 2 on every patient |
| Durable topology after restart | Present | Present, unchanged |
| Standard patients | 3 -> 0 | 3 -> 3 |
| Emergency patients | 2 -> 0 | 2 -> 2 |
| Same original IDs and payloads recovered | No patients remained | Verified for all five |

Each run used a newly generated five-patient batch. “Same patients” means unchanged within the current run, not the IDs from the earlier baseline. The five lost baseline patients were not recovered or republished.

**Conclusion:** Mission 2's persistence mechanism is implemented and validated for the tested abrupt broker-process crash with intact storage. Queue durability preserved the corridors; message persistence preserved their occupants; confirms established successful broker acceptance before failure. The platform and routing rules continued to exist without setup.

The experiment does **not** show high availability: there is one broker, with no failover replica, and it cannot serve requests while stopped. It does not show survival of physical host power loss, disk corruption/loss, deleted volumes, administrative message removal, or every possible failure. The physical reinforcement represents infrastructure resilience; this change adds recoverable message state, not replicated infrastructure. No cluster, consumers, load balancing, quarantine or observability was introduced.

### Report evidence and verification status

Capture terminal output for:
- The initial 0/0 counts and the five confirmed publications above.
- Pre-crash and post-restart queue counts using:
  ```bash
  docker exec hospital-mission2-baseline rabbitmqctl list_queues -p / \
    name type durable messages_ready messages_unacknowledged consumers
  ```
- The SIGKILL / exit-137 / restart transcript, including the readiness retry.
- Identical container ID, hostname and storage mount:
  ```bash
  docker inspect hospital-mission2-baseline --format '{{json .Id}} {{json .Config.Hostname}} {{json .Mounts}}'
  ```
- The five payload comparison successes and the contrast with Entry 7's 0/0 result.

Capture Management UI screenshots at **http://localhost:15673**, guest/guest:
1. **Overview:** broker version and node running after restart.
2. **Queues:** both queue names, durable feature, standard **3 Ready**, emergency **2 Ready**, **0 Unacked**.
3. **Exchanges > hospital.triage:** direct type, durable feature and both bindings.
4. **room.standard > Get messages:** request 3, choose **Nack message requeue true**; show the three original IDs, payloads and `delivery_mode: 2`.
5. **room.emergency > Get messages:** request 2 with the same requeue mode; show both original IDs, adapted JSON and `delivery_mode: 2`.

These current screenshots are **after restart**. No UI screenshots were captured during this execution; the pre-crash evidence above comes from actual CLI/API observations. If screenshots of both sides of a future repetition are required, capture them before that run's crash and label that run separately. Do not republish into these queues to manufacture a before-crash image.

**Executed checks:** all hospital Python source files compiled; actual live broker-confirmed publication, message property inspection, exact before/after payload comparison, queue count and topology checks passed. Previous Markdown contents were retained, with sequential prompt/entry numbering and no duplicate documentation files. The test broker is left running with all five persistent patients available.

---

## Entry 9: Mission 3, load balancing with prefetch and manual acknowledgements (PASSED)

**Phase / Mission:** Phase 6, Mission 3 (concepts + implementation + validation)

**Prompt (written in EN, exact text):**
> We have completed Mission 1 (Decoupling) and Mission 2 (Fault Tolerance), and I would now like to continue with Mission 3: Load Balancing (The Playmobil Bottleneck), following the requirements of Phase 6 in our Distributed Systems Architecture assignment.
>
> Refer to the previously attached picture of our physical Kapla hospital.
>
> In our physical model, the Playmobil doctors represent the Python workers responsible for treating patients. Each doctor can only handle one patient at a time. If the arrival ramps release too many marbles simultaneously, the doctors become overwhelmed because they cannot process all the patients at once.
>
> We want to reproduce this situation in our RabbitMQ architecture and prevent a worker from receiving more messages than it can handle.
>
> ### 1. Understand the problem and the concepts
>
> Before modifying the code, explain how RabbitMQ distributes messages to consumers and how we can control the number of messages delivered to each worker.
>
> Focus particularly on the following concepts, which are mandatory success criteria for this mission:
>
> - `basic_qos(prefetch_count=1)`: Explain how this setting limits the number of unacknowledged messages delivered to a consumer.
> - Manual acknowledgements (`auto_ack=False`): Explain why RabbitMQ should wait for the worker to explicitly confirm that a patient has been processed.
> - `basic_ack`: Explain how the worker informs RabbitMQ that it has successfully completed its task and is ready to receive another message.
>
> Use our physical hospital as the main analogy throughout your explanation.
>
> Also clarify the difference between messages waiting in a queue, messages delivered but not yet acknowledged, and messages that have been successfully processed.
>
> ### 2. Inspect our existing implementation
>
> Before making changes, inspect the existing project files and understand how our current architecture works.
>
> Preserve the naming conventions and components established in the previous missions:
>
> - Exchange: `hospital.triage`
> - Queues: `room.standard` and `room.emergency`
> - Routing keys: `standard` and `emergency`
> - Producers: `reception.py` and `ambulance.py`
> - Ambulance adapter: `post_it_adapter()`
> - Topology configuration: `setup_topology.py`
> - Shared connection configuration: `hospital_common.py`
> - Workers: `medecin.py` or the existing worker files.
>
> Preserve the Direct Exchange architecture, message persistence, publisher confirms and mandatory publishing implemented in the previous missions.
>
> Do not unnecessarily rewrite existing components.
>
> ### 3. Implement the load-balancing mechanism
>
> Modify or create the necessary Python worker files using the pika library.
>
> The implementation must include:
>
> - `channel.basic_qos(prefetch_count=1)` to limit each worker to one unacknowledged message at a time.
> - `auto_ack=False` when registering the consumer.
> - `channel.basic_ack(delivery_tag=method.delivery_tag)` after the patient has been successfully processed.
>
> Each worker should simulate a simple medical examination using a short processing delay and print useful information about the patient being treated.
>
> The worker must acknowledge a message only after its processing has completed successfully.
>
> Explain where each instruction belongs in the code and why its position matters.
>
> If a worker fails before acknowledging a message, explain what RabbitMQ does with the unacknowledged message when its channel or connection closes.
>
> Do not introduce Dead Letter Exchanges, Dead Letter Queues or advanced exception-handling mechanisms yet. Those belong to Mission 4.
>
> ### 4. Perform an experimental validation
>
> After implementing the changes, guide me through a practical experiment to demonstrate that the workers cannot receive more than one unacknowledged patient at a time.
>
> Use the following test scenario:
>
> 1. Start RabbitMQ and configure the existing topology.
> 2. Start the Python workers.
> 3. Publish several patients in a short period using the existing producers.
> 4. Introduce a visible processing delay so that we can observe the workers treating patients individually.
> 5. Monitor the queues and consumers through the RabbitMQ Management Interface.
> 6. Observe the Ready and Unacked message counts while processing is taking place.
> 7. Verify that each worker receives another patient only after acknowledging its previous message.
>
> If appropriate, demonstrate how multiple workers consuming from the same queue can share the workload without changing the producers.
>
> Explain the difference between prefetch limits per consumer and the total number of messages waiting in a queue.
>
> Record the actual experimental results. Do not claim that a test succeeded unless it was executed and verified.
>
> ### 5. Document the results
>
> After completing the implementation and experiments, update the two existing Markdown files used throughout our project:
>
> **Markdown file 1 — Submitted Prompts**
> - Append this exact prompt as Entry 9.
> - Preserve the existing formatting and previous entries.
>
> **Markdown file 2 — Complete Prompt Log**
> - Add Entry 9 with the exact submitted prompt.
> - Include your complete technical response.
> - Document the physical-to-software mapping.
> - Explain `basic_qos(prefetch_count=1)`, `auto_ack=False` and `basic_ack`.
> - Describe the implementation and relevant code changes.
> - Include the experimental procedure and actual observations.
> - Record the conclusions and any limitations discovered.
>
> Do not create duplicate Markdown files or overwrite previous mission documentation.
>
> ### 6. Scope and working methodology
>
> Act as a technical advisor rather than simply completing the assignment without explanation.
>
> Use our physical Kapla hospital as the conceptual foundation for your decisions.
>
> Keep the implementation simple, coherent and appropriate for an academic practical assignment.
>
> Do not implement Mission 4 (Chaos Engineering), Mission 5 (Observability), monitoring dashboards or additional infrastructure features.
>
> Work progressively: explain the concepts first, inspect the existing implementation, make the necessary changes, and then guide me through the experimental validation.
>
> The final result must demonstrate that our hospital can control the flow of patients by ensuring that each doctor handles only one unacknowledged patient at a time.

**Response (actual response):**

Implemented Mission 3 with one new worker file, [hospital/medecin.py](hospital/medecin.py), and validated it live on RabbitMQ 4.4.1. No existing component was modified: producers, the Post-it adapter, topology, persistence, publisher confirms and mandatory publishing are unchanged. The three experiments below were actually executed. Their outputs are copied from the terminal, not reconstructed.

**Verified results:**

| Experiment | Consumers (prefetch) | Patients | Max Unacked per doctor | Result |
|---|---|---:|---:|---|
| A: one doctor | 1 (prefetch 1) | 6 standard | **1** | Each new pickup came only after the previous ack, every 5 s |
| B: control, QoS removed | 1 (prefetch 0 = unlimited) | 6 standard | **6** | The broker pushed all 6 at once to one doctor; after `kill -9`, the 5 unacked returned to Ready |
| C: two doctors + crash | 2 standard + 1 emergency (prefetch 1) | 5 requeued + 3 standard, 2 emergency | **1** | Workload shared; Dr-B killed mid-exam, its patient was redelivered to Dr-A (`redelivered=True`) |

### 1. Concepts, explained with the Kapla hospital

**How RabbitMQ distributes messages.** RabbitMQ *pushes* messages to consumers. It does not wait for the doctor to ask. When several consumers share one queue, it delivers in **round-robin** among those that are allowed to receive (competing consumers). By default, nothing stops it from pushing every waiting patient to the first doctor it finds. In the mock-up, that is the ramp dumping all its marbles onto one Playmobil, which is buried even though it can only examine one marble at a time. The doctor's script would receive them all into its client buffer. They would be "assigned" to that doctor, invisible to idle colleagues, and at risk if that doctor fails.

**The three states of a patient (marble):**

| State | Physical hospital | RabbitMQ / Management UI | What happens on a crash |
|---|---|---|---|
| Waiting in the queue | Marble in the corridor, no doctor touching it | **Ready** | Stays in the queue (and on disk, since Mission 2) |
| Delivered, not yet acknowledged | Marble in the Playmobil's hands, examination in progress | **Unacked** | Returned to the corridor (back to Ready) when the doctor's channel/connection closes |
| Successfully processed | Marble put down in the "treated" tray, gone from the system | No longer counted; the broker has deleted it (UI: Deliver/Ack rates) | Nothing to recover: the treatment is finished |

`Ready + Unacked` = the total messages the queue still owns. Only an ack removes a patient from the hospital.

**`auto_ack=False` (manual acknowledgement).** With `auto_ack=True`, the broker considers the patient treated **at the moment it hands it to the doctor**, and deletes it immediately. If the Playmobil then falls (crash, kill, power loss of the worker), the marble is lost, even though Mission 2 made it persistent. With `auto_ack=False`, the broker keeps a copy and marks it Unacked until the doctor explicitly says "done". Persistence protects patients in the corridor; manual acks protect patients in the doctor's hands.

**`basic_qos(prefetch_count=1)`.** QoS sets the **maximum number of unacknowledged deliveries** the broker allows on this consumer. With 1, the doctor holds one marble at most: the broker will not push patient #2 until patient #1 is acked. This works *only* together with manual acks. With `auto_ack=True` there are never unacked messages, so the limit has nothing to count. In pika, `global_qos=False` (default) means the limit applies **per consumer**. That is why it models "each Playmobil has two hands", not "the hospital may treat only N patients".

**`basic_ack(delivery_tag=method.delivery_tag)`.** This is the doctor putting the marble down and raising a hand: "this patient is finished, give me the next". The `delivery_tag` is a sequence number identifying *this delivery on this channel* (we observed tags 1, 2, 3...). The broker then deletes the message, Unacked drops by 1, and since the doctor is below its prefetch limit, the next Ready patient is pushed immediately. With prefetch 1, the ack **is** the "ready for the next one" signal; there is no separate request message.

**Prefetch per consumer vs. queue depth.** The prefetch limit controls how many patients are *in one doctor's hands*. It does not limit how many patients may *wait in the corridor*. Experiment A shows Ready = 5 while Unacked = 1: the queue absorbs the burst (backpressure buffer, Phase 4), while each doctor takes a fixed slice. The total Unacked across a queue is therefore bounded by `number of consumers x prefetch` (2 x 1 = 2 in Experiment C). Throughput is scaled by adding doctors, not by raising one doctor's prefetch.

### 2. Inspection of the existing implementation

Inspected `hospital_common.py`, `setup_topology.py`, `reception.py`, `ambulance.py`, `docker-compose.yml` and `requirements.txt`.

- **No worker existed yet.** Missions 1-2 only built producers and topology, so Mission 3 creates `medecin.py` instead of modifying something.
- Producers publish to `hospital.triage` with keys `standard`/`emergency`, `delivery_mode=2`, `mandatory=True` and publisher confirms. **None of this needed changing**: load balancing is a consumer-side concern. The ramps do not need to know how many doctors exist.
- `hospital_common.py` deliberately does not contain queue names ("producers must never know them"). A worker, however, *must* name the corridor it sits at. `medecin.py` therefore imports `WAITING_ROOMS` from `setup_topology.py`, keeping queue names defined in one place, and only the consumer side uses them.
- `setup_topology.py` already declares durable queues, so the worker only does a **passive** `queue_declare`. This mirrors `check_platform_exists()`, and the worker never creates or reconfigures a room.

### 3. Implementation: `hospital/medecin.py`

```bash
python medecin.py [room] [doctor_name] [exam_seconds]
# defaults: room.standard  Dr-A  5
python medecin.py room.emergency Dr-E 3
```

The relevant code, in execution order:

```python
connection = connect()                       # shared settings from hospital_common.py
channel = connection.channel()
channel.queue_declare(queue=room, passive=True)   # corridor must already exist

channel.basic_qos(prefetch_count=1)          # (1) BEFORE basic_consume

def treat_patient(ch, method, properties, body):
    patient = json.loads(body)
    print(... patient_id, name, complaint, source, delivery_tag, redelivered ...)
    time.sleep(exam_seconds)                 # the medical examination
    ch.basic_ack(delivery_tag=method.delivery_tag)   # (3) LAST, after success
    print(... "ack sent, ready for next")

channel.basic_consume(queue=room, on_message_callback=treat_patient,
                      auto_ack=False)        # (2) manual acks
channel.start_consuming()
```

**Why each position matters:**

| Instruction | Where | Why there | If misplaced or missing |
|---|---|---|---|
| `basic_qos(prefetch_count=1)` | After opening the channel, **before** `basic_consume` | QoS applies to consumers started *after* it on that channel. Setting it first means the very first delivery is already limited | After `basic_consume`, the broker may already have pushed a batch. If missing, prefetch is unlimited (Experiment B: 6 unacked on one doctor) |
| `auto_ack=False` | Argument of `basic_consume` | It decides, at registration time, whether deliveries are tracked | `auto_ack=True` deletes the patient at delivery, so a crash mid-exam loses it and QoS has nothing to count |
| `basic_ack(delivery_tag=...)` | **Last** statement of the callback, after the exam finished | Acknowledges only *completed* work. Must use the same channel `ch` that delivered the message, because tags are per channel | Ack *before* the exam = same loss risk as auto-ack, and the next patient arrives while the current one is still in treatment. Ack never sent = the patient stays Unacked, and with prefetch 1 that doctor stops receiving |

**Worker failure before ack.** When the channel or connection of a consumer closes (crash, `kill -9`, network loss, CTRL+C), RabbitMQ **requeues every unacknowledged delivery of that channel** back into its queue as Ready. The message is marked `redelivered=True`, and the broker delivers it to another (or the same, once reconnected) consumer. Requeued messages go back near their original position, not to the tail. Nothing is lost, but the patient may be examined twice (at-least-once delivery), see Limitations. Experiment C demonstrates this live. Repeated failures of the same patient (a "poison" message) and their quarantine are left for Mission 4 (DLX/DLQ), as requested; no exception handling was added.

**Physical-to-software mapping (Mission 3 additions):**

| Physical Kapla hospital | Software |
|---|---|
| Playmobil doctor | `medecin.py` process (one consumer) |
| "Two hands, one marble" | `channel.basic_qos(prefetch_count=1)` |
| Marble in the doctor's hands | Delivered, **Unacked** message |
| Marble still rolling/queued in the corridor | **Ready** message |
| Doctor puts marble down, asks for the next | `basic_ack(delivery_tag)` |
| Doctor refuses to let the platform "forget" the marble before treatment | `auto_ack=False` |
| Two Playmobils at the end of the same corridor | Two `medecin.py` processes on `room.standard` (competing consumers) |
| A Playmobil falls; its marble rolls back into the corridor | Channel closes, unacked message requeued with `redelivered=True` |
| Examination time | `time.sleep(exam_seconds)` |

### 4. Experimental validation

**Executed:** 2026-12-02, 20:53-20:55 CET, by Claude Code (Opus 5.5).
**Environment:** RabbitMQ **4.4.1** in container `hospital-rabbitmq`, started with `docker compose up -d rabbitmq` from the project's `docker-compose.yml` (Prometheus/Grafana not started). AMQP `localhost:5672`, Management UI `http://localhost:15672`. pika **1.5.0**, Python **3.10.12** (project `.venv`, git-ignored). This is a fresh container, not the Mission 2 test broker.

**Monitoring method.** Counts were sampled about once per second with:
```bash
docker exec hospital-rabbitmq rabbitmqctl -q list_queues name messages_ready messages_unacknowledged consumers
docker exec hospital-rabbitmq rabbitmqctl -q list_consumers queue_name ack_required prefetch_count
```
`rabbitmqctl` was used for the recorded evidence because it queries queue state directly. The Management UI shows the same counters but refreshes them on a statistics interval (5 s by default), so it can lag behind a 5-second exam. **No Management UI screenshots were captured by the AI**; see "Report evidence" for how to reproduce them.

**Step 1 (topology).** `python setup_topology.py`:
```text
[topology] hospital.triage --[standard]--> room.standard
[topology] hospital.triage --[emergency]--> room.emergency
name            durable  messages_ready  messages_unacknowledged  consumers
room.emergency  true     0               0                        0
room.standard   true     0               0                        0
```

#### Experiment A: one doctor, burst of 6 patients, 5 s exam

Procedure: `python medecin.py room.standard Dr-A 5`, then `python reception.py` twice in a row (6 patients in under 1 s).

Consumer as registered by the broker (proves the settings reached RabbitMQ, not just the code):
```text
queue_name     ack_required  prefetch_count
room.standard  true          1
```

Queue observed while Dr-A worked (both reception runs printed their 6 `sent` lines at 20:53:29):
```text
20:53:29 room.standard   ready=5 unacked=1 consumers=1
20:53:33 room.standard   ready=4 unacked=1 consumers=1
20:53:39 room.standard   ready=3 unacked=1 consumers=1
20:53:44 room.standard   ready=2 unacked=1 consumers=1
20:53:49 room.standard   ready=1 unacked=1 consumers=1
20:53:53 room.standard   ready=0 unacked=1 consumers=1
20:53:59 room.standard   ready=0 unacked=0 consumers=1
```
(Duplicate samples between these lines removed; every sample in the run showed `unacked` <= 1.)

Dr-A's log:
```text
[20:53:29] [Dr-A] picked up e0130849 Alice Martin (sprained ankle, from reception) tag=1 redelivered=False
[20:53:34] [Dr-A] treated  e0130849 -> ack sent, ready for next
[20:53:34] [Dr-A] picked up 5e771a9d Bruno Petit (mild fever, from reception) tag=2 redelivered=False
[20:53:39] [Dr-A] treated  5e771a9d -> ack sent, ready for next
[20:53:39] [Dr-A] picked up d388a6bf Chloe Bernard (small cut on the hand, from reception) tag=3 redelivered=False
[20:53:44] [Dr-A] treated  d388a6bf -> ack sent, ready for next
[20:53:44] [Dr-A] picked up cabe27c5 Alice Martin (sprained ankle, from reception) tag=4 redelivered=False
[20:53:49] [Dr-A] treated  cabe27c5 -> ack sent, ready for next
[20:53:49] [Dr-A] picked up 755d3628 Bruno Petit (mild fever, from reception) tag=5 redelivered=False
[20:53:54] [Dr-A] treated  755d3628 -> ack sent, ready for next
[20:53:54] [Dr-A] picked up 931d8e61 Chloe Bernard (small cut on the hand, from reception) tag=6 redelivered=False
[20:53:59] [Dr-A] treated  931d8e61 -> ack sent, ready for next
```

**Observation:** Unacked never exceeded 1. Each `picked up` occurs in the same second as the previous `ack sent`, and Ready decreased by exactly one per ack. The burst was absorbed by the queue (Ready 5), not by the doctor. **PASS.**

#### Experiment B (control): the same doctor without `basic_qos`

Purpose: reproduce the "buried Playmobil" problem to show what the prefetch limit prevents. A **scratch copy** of `medecin.py` with only the `basic_qos` line removed was used (`diff` showed exactly `< channel.basic_qos(prefetch_count=1)`). The project file was not changed. The scratch copy's start-up banner still printed "prefetch=1" because that is static text. The broker's consumer listing below shows the real value.

```text
queue_name     ack_required  prefetch_count
room.standard  true          0
published 6 at 20:54:14
20:54:14 room.standard   ready=0 unacked=6 consumers=1
20:54:17 room.standard   ready=0 unacked=6 consumers=1
20:54:19 room.standard   ready=0 unacked=5 consumers=1
--- Dr-NoQoS killed (-9) at 20:54:23
20:54:24 room.standard   ready=5 unacked=0 consumers=0
```
```text
[20:54:14] [Dr-NoQoS] picked up ed691220 Alice Martin (sprained ankle, from reception) tag=1 redelivered=False
[20:54:19] [Dr-NoQoS] treated  ed691220 -> ack sent, ready for next
[20:54:19] [Dr-NoQoS] picked up 928b8d51 Bruno Petit (mild fever, from reception) tag=2 redelivered=False
```

**Observation:** `prefetch_count=0` (unlimited). All 6 patients went to one doctor immediately (Ready 0 / Unacked 6), although it still examined them one by one. No other doctor could have helped: the corridor looked empty. After `kill -9` (the worker dies before acking), **all 5 unacked patients, including Bruno Petit who was mid-exam, returned to Ready**. This is also a first demonstration of the requeue-on-close behaviour, thanks to `auto_ack=False`.

#### Experiment C: two doctors share one room, one doctor crashes mid-exam

Procedure: the 5 patients left by Experiment B were still Ready in `room.standard`. Started `Dr-A` and `Dr-B` on `room.standard` (5 s) and `Dr-E` on `room.emergency` (3 s). Published `reception.py` (3) and `ambulance.py` (2, through `post_it_adapter()`), with no producer change. At about +7 s, sent `kill -9` to Dr-B.

```text
queue_name      ack_required  prefetch_count
room.emergency  true          1
room.standard   true          1
room.standard   true          1
[reception] sent 9eb1e6c7 Alice Martin -> key 'standard'
[reception] sent 05c61263 Bruno Petit -> key 'standard'
[reception] sent 49ba6f63 Chloe Bernard -> key 'standard'
[ambulance] 'AMB-42|DUPONT JEAN|CARDIAC ARREST|1432' -> 81903211 Jean Dupont -> key 'emergency'
[ambulance] 'AMB-17|LEROY MARIE|SEVERE BURNS|1440' -> dababe0f Marie Leroy -> key 'emergency'
20:54:44 room.emergency  ready=1 unacked=1 consumers=1
20:54:44 room.standard   ready=4 unacked=2 consumers=2
20:54:50 room.emergency  ready=0 unacked=0 consumers=1
20:54:50 room.standard   ready=2 unacked=2 consumers=2
=== 20:54:51 kill -9 Dr-B (mid-exam)
20:54:51 room.standard   ready=3 unacked=1 consumers=1
20:54:54 room.standard   ready=2 unacked=1 consumers=1
20:54:58 room.standard   ready=1 unacked=1 consumers=1
20:55:04 room.standard   ready=0 unacked=1 consumers=1
20:55:09 room.standard   ready=0 unacked=0 consumers=1
```
(Duplicate samples removed; emergency stayed 0/0 after 20:54:50.)

Doctor logs:
```text
--- Dr-A
[20:54:39] [Dr-A] picked up 928b8d51 Bruno Petit (mild fever, from reception) tag=1 redelivered=True
[20:54:44] [Dr-A] treated  928b8d51 -> ack sent, ready for next
[20:54:44] [Dr-A] picked up 5e631b38 Alice Martin (sprained ankle, from reception) tag=2 redelivered=True
[20:54:49] [Dr-A] treated  5e631b38 -> ack sent, ready for next
[20:54:49] [Dr-A] picked up 48ceaaa6 Chloe Bernard (small cut on the hand, from reception) tag=3 redelivered=True
[20:54:54] [Dr-A] treated  48ceaaa6 -> ack sent, ready for next
[20:54:54] [Dr-A] picked up 9eb1e6c7 Alice Martin (sprained ankle, from reception) tag=4 redelivered=True
[20:54:59] [Dr-A] treated  9eb1e6c7 -> ack sent, ready for next
[20:54:59] [Dr-A] picked up 05c61263 Bruno Petit (mild fever, from reception) tag=5 redelivered=False
[20:55:04] [Dr-A] treated  05c61263 -> ack sent, ready for next
[20:55:04] [Dr-A] picked up 49ba6f63 Chloe Bernard (small cut on the hand, from reception) tag=6 redelivered=False
[20:55:09] [Dr-A] treated  49ba6f63 -> ack sent, ready for next
--- Dr-B
[20:54:39] [Dr-B] picked up d335a294 Chloe Bernard (small cut on the hand, from reception) tag=1 redelivered=True
[20:54:44] [Dr-B] treated  d335a294 -> ack sent, ready for next
[20:54:44] [Dr-B] picked up a1572ee9 Bruno Petit (mild fever, from reception) tag=2 redelivered=True
[20:54:49] [Dr-B] treated  a1572ee9 -> ack sent, ready for next
[20:54:49] [Dr-B] picked up 9eb1e6c7 Alice Martin (sprained ankle, from reception) tag=3 redelivered=False
        (killed at 20:54:51, no ack)
--- Dr-E
[20:54:44] [Dr-E] picked up 81903211 Jean Dupont (cardiac arrest, from ambulance:AMB-42) tag=1 redelivered=False
[20:54:47] [Dr-E] treated  81903211 -> ack sent, ready for next
[20:54:47] [Dr-E] picked up dababe0f Marie Leroy (severe burns, from ambulance:AMB-17) tag=2 redelivered=False
[20:54:50] [Dr-E] treated  dababe0f -> ack sent, ready for next
```

**Observations:**
1. **Workload sharing without changing producers:** while both were alive, Dr-A and Dr-B picked up a patient every 5 s in parallel, and `room.standard` showed Unacked = 2 = 2 consumers x prefetch 1, never more. The 5 patients requeued in Experiment B (`redelivered=True`) were treated, which proves Experiment B lost nothing.
2. **Failure before ack:** Dr-B received `9eb1e6c7` (tag 3) at 20:54:49 and was killed at 20:54:51 without acking. At that instant `room.standard` went from Ready 2 / Unacked 2 to **Ready 3 / Unacked 1** and consumers from 2 to 1: the patient was put back in the corridor. Dr-A picked it up at 20:54:54 with **`redelivered=True`** and treated it.
3. **Rooms are independent:** Dr-E treated the two ambulance patients (adapted by the Post-it) in `room.emergency` at its own pace (3 s), unaffected by the standard room.
4. **Final state** (after CTRL+C of Dr-A and Dr-E, whose shutdown printed the "leaving" line): both queues `ready=0 unacked=0 consumers=0`. Across the three runs, 15 standard patients (6 + 6 + 3) and 2 emergency patients were published. All 17 were treated to completion and acked (A: 6; B: 1; C: 8 standard + 2 emergency). `9eb1e6c7` was examined twice (started by Dr-B, completed by Dr-A). The broker holds none. **PASS.**

### 5. Conclusions

- Each doctor holds **at most one unacknowledged patient**: verified on the broker (`prefetch_count 1`, `ack_required true`) and by the counts (Unacked <= 1 per consumer in every sample of A and C).
- A doctor receives the next patient **only after** its `basic_ack`, as shown by the matching `ack sent` / `picked up` timestamps.
- Removing the QoS line reproduces the overload (6 unacked on one doctor), so the limit is what prevents the "buried Playmobil".
- Load balancing is achieved by **adding consumers to the same queue**. Producers, exchange, bindings and routing keys did not change. The ramps do not know how many doctors there are (Mission 1's decoupling is preserved).
- Manual acks + persistence (Mission 2) together mean a patient is safe in the corridor *and* in the doctor's hands: a worker crash requeues its unacked patient.

### 6. Limitations discovered

1. **At-least-once, not exactly-once.** If a doctor finishes the exam but crashes *before* the ack reaches the broker, the patient is redelivered and examined twice. `redelivered=True` is a hint, not proof of a duplicate. Real treatment would need an idempotent worker (e.g. a record of treated `patient_id`s). Not implemented, out of scope.
2. **Poison patients.** A message that always makes the worker fail would be requeued and redelivered indefinitely. Handling it (reject, DLX/DLQ) is Mission 4, deliberately not implemented.
3. **Ordering is not global.** With several doctors and requeues, patients are no longer finished in strict arrival order (e.g. `9eb1e6c7` was finished after `05c61263` had been picked up). FIFO holds for the queue, not for completion across consumers.
4. **Throughput vs. fairness.** Prefetch 1 means each doctor is idle for one network round trip between patients. This is negligible for 5-second exams, but for very short tasks a higher prefetch would be faster at the cost of fairness. Priority between standard and emergency comes from separate rooms with their own doctors, not from prefetch.
5. **Long exams with `BlockingConnection`.** `time.sleep()` inside the callback blocks pika's I/O loop, so heartbeats are not answered during the exam. Exams longer than the negotiated heartbeat timeout (60 s by default) would make the broker close the connection and requeue the patient. The broker also enforces a delivery acknowledgement timeout (30 min by default). The short delays used here are well within both.
6. **Single broker.** All this runs on one RabbitMQ node: no high availability (see Entry 8).

### Report evidence

Terminal outputs above (A, B, C) are the recorded evidence. For **Management UI screenshots** (http://localhost:15672, guest/guest), repeat Experiment A or C and capture **during** the exams. Use a longer exam, e.g. `python medecin.py room.standard Dr-A 15`, so the UI's sampled counters have time to refresh:
1. **Queues** tab: `room.standard` with e.g. **Ready 5 / Unacked 1** (one doctor) or **Unacked 2** (two doctors), and Consumers = 1 or 2.
2. **Queues > room.standard > Consumers** section: each consumer with **Prefetch count 1** and **Ack required: ●**.
3. The same page after `kill -9` of one doctor: Consumers drops by one and Ready increases by one.
4. The message rate chart: **Deliver** and **Ack** rates following each other.

These screenshots were **not** taken during this execution; label them with the run in which they are captured.

**Executed checks:** all `hospital/*.py` files compile; experiments A, B and C were run live with the outputs above; final queue state 0/0 with no consumers. The broker container `hospital-rabbitmq` is left running.

---

## Entry 10: Mission 4, the poisoned marble: DLX / DLQ concepts and proposed design (no code change)

**Phase / Mission:** Phase 6, Mission 4 (concepts + proposed design only; code not modified)

**Prompt (written in EN, exact text):**
> I need to do the missions that's why I stash the changes, i'm gonna develop the mission 4 only in this time. Dont check the statsh. So give me the explication again, for this: 
>
> Mission 4 — Chaos Engineering: The Poisoned Marble
>
> Imagine that a black marble represents a toxic message, such as corrupted JSON. Whenever a Python worker receives this message, processing consistently raises an exception.
>
> If the worker repeatedly requeues the message, it can create an infinite processing loop and prevent other patients from being processed properly.
>
> Your challenge:
>
> Explain how to configure RabbitMQ and handle exceptions in Python so that:
>
> A toxic message is removed from its original queue after its first processing failure.
>
> The message is automatically redirected to a separate quarantine area instead of being requeued indefinitely.
>
> Other valid patient messages continue to be processed normally.
>
> Your explanation must cover:
>
> What a Dead Letter Exchange (DLX) is.
>
> What a Dead Letter Queue (DLQ) is.
>
> How to configure the main queues to send rejected messages to the DLX.
>
> How to use basic_reject(requeue=False) or basic_nack(requeue=False) in the Python exception handler.
>
> The difference between acknowledging a successfully processed message, requeuing a message, and rejecting a message without requeueing.
>
> First explain the concepts and proposed solution clearly. Do not modify the code yet. Inspect the existing project architecture before recommending any changes, and preserve the features already implemented in previous missions.

**Response (summary):**

*Inspected architecture (committed code, Missions 1 to 3):* direct exchange `hospital.triage` (durable); durable queues `room.standard` and `room.emergency` with no arguments; producers publish persistent JSON with `mandatory=True` and publisher confirms; `medecin.py` uses `basic_qos(prefetch_count=1)`, `auto_ack=False` and `basic_ack` after the exam. `json.loads(body)` runs at the start of the callback with no `try/except`.

*Current behaviour with a black marble (expected from reading the code, not executed):* `json.loads` raises `JSONDecodeError`; the exception propagates out of `start_consuming()` and the doctor process crashes; the delivery was never acked, so on disconnect the broker requeues it at its original position (head of the classic queue) with `redelivered=True`; the next doctor receives it and crashes too. This is exactly the assignment's infinite loop: one marble paralyzes the room and takes down every doctor in turn.

*Concepts:*
- **DLX:** an ordinary exchange that a queue names in its `x-dead-letter-exchange` argument. When a message "dies" in that queue (consumer reject/nack with `requeue=False`, TTL expiry, length-limit overflow, quorum delivery limit), the broker removes it and republishes it to the DLX, adding an `x-death` header (source queue, `reason=rejected`, count, time, original routing key). Physical model: a trapdoor next to the doctor's table.
- **DLQ:** an ordinary durable queue bound to the DLX, with no doctor. Physical model: the quarantine box at the bottom of the trapdoor chute. Marbles wait there for inspection; they are not lost and block nobody.
- **ack / requeue / reject without requeue:**

| Doctor's decision | Call | Broker | Use |
|---|---|---|---|
| Treated | `basic_ack(tag)` | deletes the message, frees the prefetch slot | success (Mission 3) |
| Try again | `basic_reject/basic_nack(tag, requeue=True)` | puts it back at the head of the same queue, `redelivered=True`, redelivers at once | transient errors only; for a poison message it is a hot infinite loop |
| Toxic | `basic_reject/basic_nack(tag, requeue=False)` | removes it from the queue; with a DLX it is dead-lettered, without one it is silently discarded | permanent errors (corrupted JSON, missing fields) |
| No answer (crash) | none | requeued on disconnect | crash safety (Mission 3, experiment B) |

`basic_reject` is standard AMQP 0-9-1 (one message); `basic_nack` is a RabbitMQ extension that adds `multiple=True`. With `prefetch_count=1` they are equivalent; `basic_reject(requeue=False)` is recommended.

*Proposed design (not implemented yet):*
1. `setup_topology.py`: declare the fanout exchange `hospital.quarantine` (durable) and the durable queue `room.quarantine` bound to it, **before** the rooms (a missing DLX makes dead letters vanish). Declare both rooms with `arguments={"x-dead-letter-exchange": "hospital.quarantine"}`. The quarantine stays out of `WAITING_ROOMS`, has no DLX itself and no length limit. Exchange, bindings, routing keys and producers are unchanged.
2. Queue arguments cannot change on an existing queue: the existing rooms must be deleted once, while empty (`rabbitmqctl delete_queue <room> --if-empty`), and redeclared. A runtime policy (`dead-letter-exchange`) is the production alternative but moves topology out of the Python code. The live broker's rooms currently carry arguments not declared by the committed `setup_topology.py`, and `room.emergency` holds 12 ready messages, so a doctor must empty it first.
3. `medecin.py`: parse and examine inside `try`; on `except Exception` call `ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)` and log the raw bytes (fields may not exist); `basic_ack` only on success. `KeyboardInterrupt` is not an `Exception`, so CTRL+C still requeues the patient as in Mission 3. The reject frees the prefetch slot, so the doctor immediately receives the next valid patient. Every exception is treated as permanent because the worker has no external dependency that can fail transiently.
4. New chaos tool `poison.py`: publishes black marbles (broken JSON, and valid JSON without the patient fields) to `hospital.triage` with key `standard`, knowing only the exchange and the key (Mission 1 decoupling kept).

*Planned validation:* baseline with the current code (expected crash loop); then valid / poison / valid with the new code (expected: ack, quarantine, ack; `room.standard` 0/0; `room.quarantine` with `x-death reason=rejected, count=1`); regression checks for Mission 2 (quarantine durable, messages persistent) and Mission 3 (prefetch 1, unacked <= 1).

*Limitations identified:* a poison that kills the process before `basic_reject` (OOM, segfault, `os._exit`) still loops, because classic queues have no delivery limit (a quorum queue with `x-delivery-limit` would fix it); dead-lettering from classic queues is at-most-once inside the broker; the quarantine is unbounded and unmonitored until Mission 5.

**Results:** none yet (explanation only, no code modified, nothing executed on the broker).

---

## Entry 11: Missions 1 to 4, project README with the validation status

**Phase / Mission:** Phase 6, Missions 1 to 4 (documentation only; no code change)

**Prompt (written in EN, exact text):**
> I want a readme that show the validations of the mission (until this moment) from the mission 1 to 4 @"sujet_de_tp_architecture_asynchrone (1) en-US.md"  and @hospital/

**Response (summary):**

Created `README.md` at the repository root (it did not exist in the committed code). Contents:
- Validation status table: Mission 1 PASSED (Entries 5, 6), Mission 2 PASSED (Entries 7, 8), Mission 3 PASSED (Entry 9), Mission 4 **not validated** (design only, Entry 10).
- Physical-to-software mapping (ramps, Post-it adapter, platform, nurse's rules, corridors, Playmobil doctor, quarantine marked as not implemented).
- Setup (`docker compose up -d rabbitmq`, venv, `pip install -r hospital/requirements.txt`, run scripts from `hospital/`), a queue-watch command, and a warning about `PRECONDITION_FAILED` with the command to recreate a clean broker.
- For each mission: goal, implementation, commands to reproduce, expected output, the **recorded** results copied from the prompt log entries, and the screenshots to capture.
- Mission 4: the problem in the current code (expected, not run), the planned DLX/DLQ design and ack/requeue/reject table, and a validation table whose "Actual" column says *not run*.

No experimental result was invented: Missions 1 to 3 cite only results already recorded in Entries 5 to 9, and the README states that the Mission 2 results came from a dedicated test broker on port 5673. The read-only commands `rabbitmqctl list_bindings` and `list_consumers` were checked against the live broker, along with the `docker compose rm -s -f -v` flags. The `sed '/channel.basic_qos/d'` command for the Mission 3 control copy was checked with `diff` (it removes only the `basic_qos` call). The experiments themselves were **not** re-run for this README.

---

## Entry 12: Mission 5, hospital KPIs and observability design (no code change)

**Phase / Mission:** Phase 6, Mission 5 (KPIs, architecture, metric types and dashboard design only; code not modified)

**Prompt (written in EN, exact text):**
> We have now reached Mission 5: Observability (The Hospital Director), following the previous missions of our Distributed Systems Architecture assignment.
>
> I would like to approach this mission from a different perspective. Until now, we have been working directly with the physical hospital, watching the marbles move through the corridors and checking how the Playmobil doctors handle patients. However, imagine that I have now been promoted to Hospital Director. I am working in an office upstairs and can no longer see what is happening inside the hospital.
>
> I still need to know whether patients are waiting too long, whether the doctors are keeping up with incoming patients, whether the quarantine room is filling up with poisoned patients, and whether we need to add more doctors to handle the workload.
>
> In other words, I need a way to monitor the hospital in real time without having to inspect RabbitMQ manually.
>
> ### 1. Define the most important hospital KPIs
>
> Before implementing anything, help me identify 4 or 5 meaningful KPIs that a Hospital Director should monitor.
>
> I was thinking about the following indicators:
>
> - **Patient throughput:** How many patients are successfully treated over time.
> - **Waiting room occupancy:** How many patients are waiting in each specialty queue.
> - **Treatment duration:** How long doctors take to process a patient.
> - **Quarantine occupancy:** How many poisoned or rejected patients are accumulating in the quarantine room.
> - **Doctor workload:** How many doctors are currently working and whether the available workers are sufficient for the incoming workload.
>
> Review these suggestions and tell me whether they are appropriate. For each KPI, explain what it measures and, more importantly, what operational decision I could make based on it.
>
> For example, when should I consider adding another doctor? How can I identify a queue that is growing faster than patients are being treated?
>
> ### 2. Design the observability architecture
>
> Based on our existing RabbitMQ hospital architecture, help me design an observability solution using Prometheus and Grafana.
>
> I would like you to explain how the different components work together:
>
> - Python workers expose application metrics.
> - Producers expose relevant information about incoming patients.
> - Prometheus collects the metrics through its pull-based mechanism.
> - RabbitMQ exposes its own internal broker metrics through the `rabbitmq_prometheus` plugin.
> - Grafana uses the collected data to display the hospital's operational status.
>
> Also, explain which metrics should be collected directly from RabbitMQ and which ones we need to implement ourselves in Python.
>
> ### 3. Choose the appropriate Prometheus metric types
>
> For each KPI, identify whether we should use a Counter, Gauge or Histogram.
>
> Explain why each metric type is appropriate and give examples of the measurements we should expose.
>
> I would particularly like to understand how we can measure patient throughput, queue occupancy and treatment duration without relying on raw application logs.
>
> ### 4. Inspect our existing project
>
> Before proposing implementation changes, inspect the current hospital project and understand how Missions 1 to 4 are implemented.
>
> Keep our existing architecture and naming conventions, including:
>
> - Exchange: `hospital.triage`
> - Queues: `room.standard` and `room.emergency`
> - The quarantine queue introduced in Mission 4.
> - Producers: `reception.py` and `ambulance.py`
> - Worker implementation: `medecin.py` and any related worker files.
> - Topology configuration: `setup_topology.py`
> - Shared connection configuration: `hospital_common.py`
>
> Preserve the existing Direct Exchange, persistent messages, publisher confirms, mandatory publishing, prefetch limits, manual acknowledgements and Dead Letter Exchange/Dead Letter Queue mechanism.
>
> Do not rewrite working components unnecessarily.
>
> ### 5. Proposed dashboard
>
> Finally, describe how you would organize a Grafana dashboard for someone who manages the hospital rather than develops the application.
>
> Suggest the most useful panels, what each one should display, and which warning thresholds could indicate an operational problem.
>
> For now, focus on the design and technical explanation. Do not modify the code yet.
>
> I want to understand the monitoring architecture and agree on the KPIs before moving to implementation.

**Response (summary):**

*Read-only inspection of the running stack (facts verified, nothing changed):*
- `rabbitmq_prometheus` 4.4.1 is enabled and Prometheus scrapes `rabbitmq:15692/metrics` (target `up`). That default endpoint is **aggregated**: `rabbitmq_queue_messages_ready 4` had no `queue` label, while `rabbitmqctl list_queues` showed the 4 messages were all in `room.quarantine`. Per-queue series (`rabbitmq_detailed_queue_messages_ready{queue="room.quarantine"} 4`, `..._messages_unacked`, `..._consumers`) only appear on `/metrics/detailed?family=queue_coarse_metrics&family=queue_consumer_count`.
- No per-queue publish counter was exposed (`/metrics/per-object` and the `queue_delivery_metrics` / `channel_queue_exchange_metrics` families returned none), so arrivals per room must come from the producers or be derived.
- Counter reset observed: `rabbitmq_global_messages_dead_lettered_rejected_total` (classic) was 0 although the quarantine held 4 persistent messages, because the broker restarted after they were dead-lettered. Gauges (queue depth) survive a restart with persistent messages, counters do not.
- Grafana had 0 dashboards: the provisioning folder is `grafana/provisioning/dashboard` (Grafana reads only `dashboards/`), the provider path `/var/lib/grafana/dashboards` does not exist in the container, and `grafana/dashboards/prometheus.yml` is empty (dashboards are JSON). The datasource provisioning is correct.
- Python processes run on the host and Prometheus runs in Docker (Docker Desktop on WSL2): targets must be `host.docker.internal:<port>`. `prometheus_client` is not installed (only `pika 1.5.1`).
- `reception.py` and `ambulance.py` exit in under a second, so a pull-based scrape (every 5 s) would almost never see them. The ambulance `arrival_time` is rebuilt from a legacy HHMM (sample values fixed at 14:32/14:40), so it cannot measure waiting time; `poison.py` messages have no time at all.

*KPI review:* the five proposed KPIs were kept with three amendments: (1) add **patient waiting time** (time in the waiting room), the KPI that answers "are patients waiting too long" (treatment duration measures doctors, occupancy measures how many, neither measures how long); (2) read throughput only next to the arrival rate; (3) express doctor workload as utilization and load ratio (rho = arrival rate x mean treatment time / doctors), not headcount. Decision rules: add a doctor when utilization > 0.8 or the queue grows (`deriv` > 0) for 10 min, or p95 waiting time exceeds the room target; do not add doctors when the problem is the quarantine (poison) or a slower treatment duration; move a doctor between rooms when one is overloaded and the other idle; never leave a room with patients and 0 consumers.

*Architecture:* each Python process starts `prometheus_client.start_http_server(port)` in a daemon thread (it never touches the pika channel); Prometheus pulls `/metrics` every 5 s from the broker (aggregate + detailed jobs), the doctors (ports 8101-8104) and the producers (8001, 8002); Grafana queries Prometheus with PromQL. Broker metrics = state of the corridors (ready, unacked, consumers, quarantine depth, global dead-letter and unroutable counters). Python metrics = meaning of the work (treated vs rejected per doctor, error type, treatment and waiting time, arrivals by source, publish failures). Producers: keep the one-shot mode unchanged and add an optional continuous mode exposing `/metrics` (Pushgateway rejected: built for batch job results, counters of repeated short runs overwrite each other). Warning noted: `rabbitmq_detailed_queue_consumer_utilisation` is not doctor busy time.

*Metric types proposed:* Counters `hospital_patients_treated_total{queue,doctor}`, `hospital_patients_rejected_total{queue,doctor,error}`, `hospital_patients_arrived_total{source,severity}`, `hospital_publish_failures_total{source,reason}`; Histograms `hospital_treatment_duration_seconds{queue,doctor}` and `hospital_waiting_time_seconds{queue}` (buckets placed on the alert thresholds); Gauge `hospital_doctor_busy{queue,doctor}`. Label `queue` uses the RabbitMQ queue names so PromQL can join with `on(queue)`; no `patient_id` label (cardinality). Waiting time uses the standard AMQP `timestamp` property set at publish (additive change; persistence, confirms and `mandatory` untouched).

*Planned minimal changes (not done):* `medecin.py` (metrics around the existing ack/reject, Mission 3/4 semantics unchanged), producers (`timestamp` property + optional continuous mode), `prometheus.yml` (detailed and Python jobs), `docker-compose.yml` (dashboard mount, `extra_hosts`), Grafana provisioning fix, `requirements.txt`. `setup_topology.py`, `hospital_common.py` connection code and `poison.py` unchanged.

*Dashboard proposed:* rows "Right now" (stats: patients waiting, estimated wait, doctors on duty, quarantine, treated last hour), "Are we keeping up?" (arrivals vs treated, occupancy), "How long?" (waiting and treatment p50/p95), "Staffing" (utilization, busy vs present doctors), "Safety" (quarantine level and inflow by error, failed publishes), collapsed "Technical" (`up`). Thresholds scaled to the TP time scale (emergency wait 30 s / 60 s, standard 2 min / 5 min, utilization 0.7 / 0.9, quarantine >= 1 / +5 in 15 min, 0 doctors with patients waiting = red).

**Results:** none (design only, no code modified, no experiment run). The facts listed under the inspection come from read-only commands on the running stack.

---

## Entry 13: Mission 5, instrumentation, Prometheus, Grafana dashboard and pipeline validation (PASSED)

**Phase / Mission:** Phase 6, Mission 5 (implementation + experiment; design in Entry 12)

**Prompt (written in EN, exact text):**
> Your proposed observability architecture makes sense. I would now like to move forward with the implementation of Mission 5.
>
> The objective is to give the Hospital Director a real-time overview of the hospital without changing the messaging architecture we have developed in the previous missions.
>
> ### 1. Implement Python instrumentation
>
> Use the `prometheus_client` library to expose our custom business metrics.
>
> I want to understand how the instrumentation works, so explain the important parts of the implementation as you introduce them.
>
> Please consider the following metrics:
>
> - Total patients successfully treated.
> - Number of patients currently waiting in each room.
> - Treatment duration.
> - Number of poisoned patients redirected to quarantine.
> - Number of active doctors.
>
> Use the appropriate Prometheus metric types:
>
> - `Counter` for cumulative events.
> - `Gauge` for values that can increase or decrease.
> - `Histogram` for measuring treatment duration and calculating latency percentiles.
>
> Instrument the existing `medecin.py` worker and, where appropriate, our producers (`reception.py` and `ambulance.py`).
>
> Expose the Python metrics through an HTTP `/metrics` endpoint so Prometheus can scrape them.
>
> Pay particular attention to the difference between a patient being published, delivered, successfully treated and rejected. We should not count a patient as treated simply because it was received.
>
> Also, avoid introducing unnecessary metrics or labels that could create excessive time-series cardinality.
>
> ### 2. Enable RabbitMQ monitoring
>
> I would also like to monitor the broker itself, not just our Python application.
>
> Inspect our existing Docker configuration and enable the `rabbitmq_prometheus` plugin.
>
> Use RabbitMQ's built-in Prometheus endpoint, which should be available on port `15692` in our current configuration.
>
> Explain which useful metrics RabbitMQ already provides, particularly:
>
> - Ready messages.
> - Unacknowledged messages.
> - Number of consumers.
> - Message publish, delivery and acknowledgement rates.
> - Queue-level activity.
>
> Avoid duplicating broker metrics in Python if RabbitMQ already exposes them reliably.
>
> ### 3. Configure Prometheus
>
> Create or update the Prometheus configuration so that it collects metrics from:
>
> - The Python application.
> - RabbitMQ's Prometheus endpoint.
>
> Explain how the scrape configuration works and how frequently metrics should be collected for our practical assignment.
>
> Make sure the targets and ports match our actual Docker and Python configuration.
>
> ### 4. Design the Grafana dashboard
>
> Now I want to be able to open Grafana and understand the hospital's health at a glance.
>
> Create an executive dashboard with panels for:
>
> 1. **Patient throughput:** patients successfully treated per minute.
> 2. **Waiting room occupancy:** Ready messages in `room.standard` and `room.emergency`.
> 3. **Treatment latency:** average treatment duration and a useful percentile such as p95.
> 4. **Quarantine:** number of poisoned patients accumulating in the quarantine queue and their rejection rate.
> 5. **Doctor capacity:** active consumers/doctors compared with the current workload.
>
> For each panel:
>
> - Choose an appropriate Grafana visualization.
> - Provide the PromQL query.
> - Explain what the panel tells the Hospital Director.
> - Suggest reasonable warning thresholds and explain what operational decision they should trigger.
>
> I would particularly like to see how `rate()` and `histogram_quantile()` work in practice.
>
> If possible, generate an importable Grafana dashboard JSON rather than only describing the panels.
>
> ### 5. Validate the complete monitoring pipeline
>
> Once everything is configured, guide me through a practical validation.
>
> I would like to:
>
> 1. Start the RabbitMQ, Prometheus and Grafana services.
> 2. Start the instrumented Python workers.
> 3. Publish standard and emergency patients.
> 4. Observe the metrics changing as patients arrive and are treated.
> 5. Introduce a poisoned patient and verify that the quarantine metrics reflect the event.
> 6. Observe the waiting room occupancy and treatment duration in Grafana.
> 7. Add another doctor and verify that the monitoring dashboard reflects the increased capacity.
>
> Use actual experiments to verify that the metrics are being collected correctly. Do not invent successful results or screenshots.
>
> ### 6. Explain the concepts and document the work
>
> Throughout the implementation, explain the following concepts in a practical way:
>
> - Python instrumentation with `prometheus_client`.
> - Prometheus Counter, Gauge and Histogram.
> - The pull-based monitoring model.
> - The `/metrics` HTTP endpoint.
> - The `rabbitmq_prometheus` plugin.
> - Prometheus scrape targets and intervals.
> - PromQL, especially `rate()` and `histogram_quantile()`.
> - Grafana panels and dashboards.
>
> Use the hospital analogy to explain how these components work together.
>
> Finally, update our existing Prompt Log and submitted prompts file, following their current structure and chronological numbering.
>
> Document the exact prompt, your technical explanations, implementation changes, configuration files, PromQL queries, validation procedure, actual results and any limitations.
>
> Preserve all previous entries and do not create duplicate documentation files.
>
> ### 7. Important implementation constraints
>
> - Inspect the actual project files before making changes.
> - Preserve all functionality from Missions 1 to 4.
> - Do not unnecessarily rewrite existing producers, workers or topology.
> - Do not assume that a quarantine queue or monitoring configuration exists without checking the current implementation.
> - Keep the solution simple and appropriate for an academic practical assignment.
> - Work incrementally and explain important decisions.
> - Do not claim that a metric, endpoint, dashboard or experiment works until it has actually been tested.
>
> The final objective is to let me manage the hospital from my office using Prometheus and Grafana, making operational decisions based on real data rather than assumptions.

**Follow-up prompt (sent while the experiment was running, exact text):**
> Follow

(Answered with a progress check of the running experiment: it was 37 s into Phase B, producers and doctors were working. No change of plan.)

**Response (summary):**

*Inspection before any change (facts verified):*
- `rabbitmq_prometheus` 4.4.1 was already enabled by the official `rabbitmq:4-management` image (`rabbitmq-plugins list -e` → `[E*]`). Port 15692 was already published, and Prometheus already scraped the **aggregated** `/metrics` (no `queue` label).
- Grafana loaded 0 dashboards (folder `provisioning/dashboard` ignored, `grafana/dashboards/prometheus.yml` empty). `prometheus_client` was not installed.
- Network test from the Prometheus container to a test HTTP server in WSL:
  - First attempt: `host.docker.internal:8109` was refused when tried immediately after the port opened.
  - Retried about 1 s later: it worked from the default bridge network, with `--add-host host-gateway`, and with `--network host`.
  - The WSL eth0 IP (172.23.64.167) timed out.
  - Conclusion: WSL2 needs about 1 s to forward a newly opened port to the Windows host; `host.docker.internal` is the right target.

*Concepts explained (hospital analogy):*

| Concept | Hospital analogy | Technical meaning |
|---|---|---|
| Instrumentation with `prometheus_client` | A tally sheet on each doctor's door | Metric objects in the process; `start_http_server(port)` serves them as text on `/metrics` from a daemon thread that never touches the pika channel |
| Counter | Tally marks | Monotonic, reset on restart; always read through `rate()` / `increase()` |
| Gauge | A busy / free sign | A level that can go up and down |
| Histogram | Boxes `≤ le` that each treatment drops a token into | Cumulative buckets + `_sum` + `_count`, summable across doctors before `histogram_quantile()` |
| Pull model | A clerk copying every sheet every 5 s | Prometheus scrapes each target; a dead target becomes `up=0` |
| `rabbitmq_prometheus` | The building's own corridor sensors | Broker metrics on `:15692` (`/metrics` hospital-wide, `/metrics/detailed` per queue) |
| `rate(x[1m])` | — | Per-second increase computed from the samples of the last minute, extrapolated to the window edges, robust to counter resets; ×60 gives per minute |
| `histogram_quantile(0.95, sum by (le, queue)(rate(..._bucket[1m])))` | — | Finds the bucket where the 95th percent falls and interpolates linearly inside it |

*Lifecycle, and who counts each step:*
- **Published:** the producer counter, incremented only after the publisher confirm.
- **Received / routed:** broker global counters.
- **Waiting:** broker `ready`.
- **Delivered:** broker `unacked` / `delivered_consume_manual_ack`, plus the doctor's busy gauge.
- **Treated:** the doctor counter, incremented only **after** `basic_ack`.
- **Rejected:** the doctor counter after `basic_reject(requeue=False)`, plus broker `dead_lettered_rejected` and quarantine `ready`.
- Waiting patients and active doctors were deliberately **not** duplicated in Python: they come from `rabbitmq_detailed_queue_messages_ready` and `rabbitmq_detailed_queue_consumers`.

*Implementation changes:*
- `hospital/medecin.py`:
  - **Metrics defined:** `hospital_patients_treated_total{queue,doctor}` and `hospital_patients_rejected_total{queue,doctor}` (Counters); `hospital_treatment_duration_seconds{queue,doctor}` (Histogram, buckets 0.5, 1, 2, 3, 4, 5, 6, 8, 10, 15, 30, 60); `hospital_doctor_busy{queue,doctor}` (Gauge).
  - **Setup:** `disable_created_metrics()`; children created at 0 at startup, so `rate()` sees the first event; metrics page on the first free port 8101–8108, and with none free the doctor keeps working unmonitored.
  - **In the callback:** busy=1 at pickup; after `basic_ack`, `observe(perf_counter() - picked_up)`, `treated.inc()`, busy=0; after `basic_reject`, `rejected.inc()`, busy=0.
  - **Not done:** no `error` label. A new label value appearing at 1 would be missed by `rate()`, and the error type is already in the log and the `x-death` header.
- `hospital/reception.py`, `hospital/ambulance.py`:
  - **Shared publish function:** the publish code moved into `publish_patient()` without changing its arguments.
  - **Publish counter:** `hospital_patients_published_total{source,severity,outcome=confirmed|unroutable}`, with `source="ambulance"` rather than the vehicle id.
  - **Continuous mode:** `--every N` serves `/metrics` on 8001 / 8002 and waits with `connection.sleep()` so heartbeats are served.
  - **Unchanged:** the one-shot default.
- `hospital/requirements.txt`: `prometheus_client>=0.20,<1` (0.26.0 installed).
- `prometheus/prometheus.yml`: `scrape_interval: 5s` (3–5 s exams; `[1m]` windows = 12 samples, above the minimum of 4). Jobs: `rabbitmq` (unchanged), `rabbitmq-queues` (`/metrics/detailed`, params `vhost=/`, `family=queue_coarse_metrics,queue_consumer_count`), `hospital-doctors` (`host.docker.internal:8101-8108`), `hospital-producers` (`:8001`, `:8002`). `promtool check config`: SUCCESS.
- `docker-compose.yml`: Prometheus `extra_hosts: host.docker.internal:host-gateway`; Grafana mounts `./grafana/dashboards:/etc/grafana/dashboards:ro`. The `rabbitmq` service was not modified: recreating it changes the node name and, without a data volume, would lose the stored messages. `docker compose up -d --no-deps prometheus grafana` kept the same RabbitMQ container (`2a8d1ba19d8f`).
- Grafana:
  - `grafana/provisioning/dashboard/` renamed to `dashboards/` (provider `hospital`, folder *Hospital*, path `/etc/grafana/dashboards`).
  - The empty `grafana/dashboards/prometheus.yml` was removed and `grafana/dashboards/hospital-director.json` added: uid `hospital-director`, 10 panels plus 4 rows, 16 queries, refresh 5 s, `datasource` template variable so the file is also importable by hand, and a `description` on every panel explaining the meaning and the decision.
- `README.md`: Mission 5 row, mapping rows, setup line, Mission 5 section, project layout.

*Dashboard panels, PromQL and thresholds* (`ROOMS` = `queue=~"room.standard|room.emergency"`):
1. Stat "Patients treated / min": `sum(rate(hospital_patients_treated_total[1m])) * 60`.
2. Stat "Patients waiting": `sum by (queue) (rabbitmq_detailed_queue_messages_ready{ROOMS})`. Emergency yellow 5, red 10; standard yellow 10, red 20 → add or move a doctor.
3. Stat "Quarantine": `sum(rabbitmq_detailed_queue_messages_ready{queue="room.quarantine"})`. Yellow 1 → inspect `x-death`; red 10 → fix the producer (more doctors do not help).
4. Stat "Doctors on duty": `sum by (queue) (rabbitmq_detailed_queue_consumers{ROOMS})`. Red at 0 → start a doctor.
5. Time series "1. Patient throughput": treated `sum by (queue) (rate(hospital_patients_treated_total[1m])) * 60` vs arrived `sum by (severity) (rate(hospital_patients_published_total{outcome="confirmed"}[1m])) * 60` (dashed). Arrived > treated for minutes → the room is losing ground.
6. Time series "2. Waiting room occupancy": ready (solid) and unacked (dashed) per queue. A rising trend → arrivals > treatments.
7. Time series "3. Treatment duration": avg `sum by (queue) (rate(hospital_treatment_duration_seconds_sum[1m])) / sum by (queue) (rate(hospital_treatment_duration_seconds_count[1m]))`; p95 `histogram_quantile(0.95, sum by (le, queue) (rate(hospital_treatment_duration_seconds_bucket[1m])))`. Dashed thresholds at 8 s / 15 s → a quality or dependency problem, not staffing.
8. Time series "4. Quarantine": depth (line, left axis) + `sum by (queue) (rate(hospital_patients_rejected_total[1m])) * 60` (red bars, right axis). Any bar → a producer is sending poison now.
9. Time series "5. Doctors: on duty, busy and needed": consumers; `sum by (queue) (hospital_doctor_busy)`; needed = `label_replace(sum by (severity) (rate(hospital_patients_published_total{outcome="confirmed"}[1m])), "queue", "room.$1", "severity", "(.*)") * on (queue) (avg duration)`. Needed > on duty → hire until on duty ≥ needed / 0.7.
10. Gauge "5. Doctor utilization": `sum by (queue) (rate(hospital_treatment_duration_seconds_sum[1m])) / sum by (queue) (rabbitmq_detailed_queue_consumers{ROOMS})`. Yellow 0.7 → plan a doctor; red 0.9 → add one now.

All 16 expressions were first run against the Prometheus API (all parsed). A regex written as `room\.` was avoided because `\.` is an invalid escape in a PromQL string.

*Validation procedure (scripted, so timings and values are real):*
1. `setup_topology.py` (no-op).
2. **A:** Dr-A (standard, 5 s) and Dr-E (emergency, 3 s); 20 s.
3. **B:** `reception.py --every 2.5` (0.4 / s, needs 2.0 doctors) and `ambulance.py --every 5` (0.2 / s, needs 0.6); 120 s.
4. **C:** `poison.py standard broken-json` and `poison.py emergency missing-fields`; 30 s.
5. **D:** Dr-B and Dr-C hired on `room.standard`; 150 s.
6. **E:** producers stopped (SIGINT), rooms drained, exact counters read from each `/metrics` page and compared with the log lines and the broker's global counters; doctors stopped.
7. Afterwards, every panel query was replayed through Grafana (`/api/ds/query`, datasource `PBFA97CFB590B2093`) over the experiment window.

**Results (actual, 2026-12-08 23:20:54 → 23:27:04; RabbitMQ 4.4.1, Prometheus 3.16.0, Grafana 13.3.2, prometheus_client 0.26.0, pika 1.5.1, WSL2 + Docker Desktop 4.46.0):**

- Before: `room.quarantine 4 0 0`, `room.emergency 0 0 0`, `room.standard 0 0 0`; Prometheus targets `rabbitmq` and `rabbitmq-queues` up, all Python targets down (nothing running).
- **A:** Dr-A on port 8101, Dr-E on 8102, both targets `up`. Dr-A `/metrics` before any patient: `hospital_patients_treated_total{doctor="Dr-A",queue="room.standard"} 0.0`, rejected 0.0, histogram count/sum 0.0, `hospital_doctor_busy 0.0`. Consumers 1 / 1; avg and p95 `NaN` (0/0, no treatment yet).

Snapshots (Prometheus instant queries; standard / emergency):

| Snapshot | treated/min | arrived/min | waiting | consumers | busy | avg s | p95 s | rejected/min | needed | utilization | growth/min | quarantine |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B +60 s | 11.17 / 11.52 | 23.86 / 12.01 | 10 / 0 | 1 / 1 | 1 / 1 | 5.00 / 3.00 | 5.95 / 3.95 | 0 / 0 | 1.99 / 0.60 | 0.93 / 0.58 | +11.17 / 0 | 4 |
| B +120 s | 12.01 / 12.01 | 24.01 / 12.01 | 22 / 0 | 1 / 1 | 1 / 1 | 5.00 / 3.00 | 5.95 / 3.95 | 0 / 0 | 2.00 / 0.60 | 1.00 / 0.60 | +12.01 / 0 | 4 |
| C +30 s | 12.01 / 12.01 | 24.01 / 12.01 | 30 / 0 | 1 / 1 | 1 / 1 | 5.00 / 3.00 | 5.95 / 3.95 | 0 / 1.06 | 2.00 / 0.60 | 1.00 / 0.60 | +13.52 / 0 | 5 |
| D +60 s | 35.33 / 12.00 | 24.01 / 12.00 | 19 / 0 | 3 / 1 | 3 / 1 | 5.00 / 3.00 | 5.95 / 3.95 | 1.06 / 0 | 2.00 / 0.60 | 0.98 / 0.60 | −13.52 / 0 | 6 |
| D +150 s | 36.01 / 12.00 | 24.02 / 12.01 | 1 / 0 | 3 / 1 | 3 / 1 | 5.00 / 3.00 | 5.95 / 3.95 | 0 / 0 | 2.00 / 0.60 | 1.00 / 0.60 | −12.01 / 0 | 6 |
| E drained | 22.92 / 7.64 | 13.91 / 6.76 | 0 / 0 | 3 / 1 | 0 / 0 | 5.00 / 3.00 | 5.95 / 3.95 | 0 / 0 | 1.16 / 0.34 | 0.64 / 0.38 | −8.23 / 0 | 6 |

- At B +120 s, Dr-A raw `/metrics`: treated 23.0; bucket `le="4.0"` 0, `le="5.0"` 0, `le="6.0"` 23, `+Inf` 23; `_sum` 115.0187 (5.0008 s per treatment); busy 1.0. Reception: `published_total{outcome="confirmed"} 48.0`, unroutable 0.0.
- **C:** both poisons confirmed and routed. Dr-E rejected the emergency one at 23:23:25 (`KeyError: 'patient_id'`, `redelivered=False`). Broker dead-lettered/min 1.06. `rabbitmqctl` at C: `room.quarantine 5`, `room.standard 32 1 1`.
- **D:** Dr-B on 8103 and Dr-C on 8104, both `up`. Dr-C rejected the standard poison at 23:24:25 (`JSONDecodeError`), 60 s after it was published, behind ~30 patients. Quarantine 6.
- **E**, exact counts:
  - Producers before stop: reception confirmed **123**, ambulance confirmed **62**, unroutable 0 / 0.
  - Doctors (`/metrics` = log lines): Dr-A treated 62, Dr-B 31, Dr-C 30 (standard **123**); Dr-E 62 (emergency **62**); rejected Dr-E 1 + Dr-C 1 = **2**; histogram `_count` = treated for every doctor.
  - Broker global deltas: received **187**, routed **187**, delivered_consume_manual_ack **187**, acknowledged **185**, dead_lettered_rejected **2**, unroutable_returned 0.
  - So 185 confirmed + 2 poisons = 187 received = 185 treated + 2 rejected.
  - Final queues: `room.quarantine 6 0 0`, both rooms 0 0 0 after the doctors left.
- **Grafana:** the dashboard is served by Grafana (folder *Hospital*), and all 16 panel queries returned data through `/api/ds/query`. Examples: waiting standard max 30.00; doctors on duty standard max 3.00; treated standard max 36.02 / min; p95 standard 5.95, emergency 3.95; needed standard max 2.00; utilization standard max 1.00; quarantine 4.00 → 6.00; rejected/min max 1.05 (emergency) and 1.10 (standard).
- **Regression (Missions 1–4):**
  - One-shot `reception.py` sent 3 patients and `ambulance.py "AMB-07|DURAND PAUL|STROKE|1512"` sent 1. Both printed as before, exited 0, and opened no port (8001 closed).
  - Routing by key, confirms and `mandatory` worked: 0 unroutable.
  - Unacked never exceeded the number of consumers (prefetch 1).
  - Poisons were rejected on first delivery and dead-lettered to `room.quarantine`.
  - The 4 test patients were drained with short doctor runs (CTRL+C: "leaving; any unacked patient returns…").

**Status: PASSED** for the monitoring pipeline: metrics exposed, scraped and queried, and the dashboard's queries return the expected values. **Not done by the AI:** screenshots of the Grafana dashboard and the Prometheus targets page (no browser available). They must be taken by the student with the time range 2026-12-08 23:20–23:28.

**Limitations observed:**
- **p95 is an estimate:** 5.95 s while every exam took 5.0008 s; bucket `(5, 6]` + linear interpolation.
- **`rate()[1m]` lag:** treated/min still 22.92 fifteen seconds after arrivals stopped.
- **Utilization stays at ~100 % while a backlog drains** even after hiring (0.98 with 3 doctors). It must be read with the queue growth (−13.5/min) and "needed" (2.0 < 3).
- **Quarantine metrics react only when a doctor reaches the poison** (60 s for the standard one).
- **"Needed"** depends on producers in `--every` mode, and on a `severity` → `room.<severity>` mapping in PromQL.
- **Double counting is possible:** a treated patient can be counted twice if the connection dies right after `basic_ack` (at-least-once; not observed).
- **Untested path:** a 9th doctor (all ports taken) is not monitored.
- **No alert rules**, only coloured thresholds.
- **Plugin enablement is implicit:** the plugin is enabled by the image, not by an explicit `enabled_plugins` file (the broker container was deliberately not recreated).

---

## Entry 14: Mission 5, Grafana dashboard screenshot added to the README as proof

**Phase / Mission:** Phase 6, Mission 5 (documentation; no code change)

**Prompt (written in EN, exact text, with one screenshot attached):**
> put this in the readme as proof:

**Response (summary):**
- The screenshot, taken by the student in VS Code's browser at `http://localhost:3000/d/hospital-director/...`, was saved as `screenshots/mission5-grafana-dashboard.png` (PNG, 1651 x 987). Time range *Last 15 minutes*, refresh 5 s, datasource Prometheus.
- `README.md`, Mission 5:
  - **Status row:** now "pipeline, dashboard queries and dashboard screenshot".
  - **Screenshots list:** replaced by the embedded image and a caption.
  - **Caption:** describes only what is visible, checked against the Entry 13 results.
  - **Project layout:** lists `screenshots/`.
- Earlier entries were not edited. Entry 13 still says the screenshots were not taken by the AI; this entry records that the student supplied the dashboard screenshot.

**What the screenshot shows (read from the image):**
- **Throughput:** legend max treated standard **36.0**, treated emergency **12.0**, arrived emergency 12.0. The tooltip at 2026-12-08 23:28:00 shows treated 0.0 for both rooms.
- **Occupancy:** legend waiting standard max **30**, waiting emergency max 1, in doctors' hands emergency max 1. A small peak after 23:27 corresponds to the one-shot regression test (3 standard + 1 emergency).
- **Treatment duration:** solid averages at 5.00 s and 3.00 s; dashed p95 lines near 6 s and 4 s (estimates of 5.95 s / 3.95 s).
- **Quarantine:** the line goes 4 → 5 → 6 with red rejection-rate bars (right axis up to about 1.2 / min).
- **Not visible:** the top stat tiles (cut off) and the Doctor capacity row (below the visible area).

**Results:** these match the values recorded in Entry 13. Still not captured: the Prometheus targets page and a raw `/metrics` output.

---

## Entry 15: Mission 6, scenario text added to the README (no code change)

**Phase / Mission:** Phase 6, Mission 6 (scenario proposal only; nothing implemented)

**Prompt (written in EN, exact text; sent twice, the second time after interrupting the logging step):**
> For the mission 6 scenario:  put in the readme word by word , whiout changing anything: 
>
> For example, the system could detect when the standard queue starts getting overloaded or when the emergency queue receives an unusually high number of requests. Instead of having to constantly check the dashboard, the director would be notified when the hospital's situation changes.
>
> I was thinking of having different status levels for the emergency department:
>
> Good: The emergency queue is under control and doctors can handle incoming patients.
>
> Warning: The number of incoming emergency requests is increasing, and the queue is starting to grow.
>
> Critical: The queue is growing faster than doctors can treat patients, and waiting times are becoming too high.
>
> Full: The emergency department has reached its defined capacity.
>
> Collapse: The system is no longer able to handle the incoming workload properly, and immediate attention is required.
>
> These alerts could be triggered automatically using the metrics collected by Prometheus and displayed in Grafana. This would give the director a quick overview of the hospital's situation and help identify problems before they become more serious.

**Response (summary):**
- Added a `## Mission 6: Scenario` section to `README.md`, just before *Project layout*, containing the pasted text unchanged. The only addition is the section heading.
- Verified with a script that the exact pasted text appears once in the README. The resent prompt did not create a duplicate.
- The validation status table was not changed: the scenario (alert levels Good / Warning / Critical / Full / Collapse for the emergency department, triggered from Prometheus metrics and shown in Grafana) is a proposal, not implemented yet.

**Results:** none (documentation only; no code, configuration or experiment).

---

## Entry 16: Project review, current architecture and state before Mission 6 implementation (no code change)

**Phase / Mission:** Phase 6, review between Mission 5 and Mission 6

**Prompt (written in EN, exact text):**
> I need that you check the actual architecture and explain me again what I do in this project and give a summary of what is the current state.

**Response (summary):**
- Re-read the assignment, README, `docker-compose.yml`, `prometheus/prometheus.yml`, the Grafana dashboard and every script in `hospital/` on branch `jhoan-resilence` (last commit `046d6c7`, working tree clean).
- Architecture as it is in the code: two producers (`reception.py` -> key `standard`, `ambulance.py` + Post-it adapter -> key `emergency`) publish persistent messages (`delivery_mode=2`, `mandatory=True`, publisher confirms) to the durable direct exchange `hospital.triage`; bindings route them to the durable queues `room.standard` and `room.emergency`; each room has `x-dead-letter-exchange=hospital.quarantine` (fanout) -> DLQ `room.quarantine`; `medecin.py` consumes with `prefetch_count=1`, manual `basic_ack`, and `basic_reject(requeue=False)` for toxic messages (`poison.py`); doctors and continuous producers expose `prometheus_client` metrics scraped by Prometheus together with the `rabbitmq_prometheus` plugin, shown on the provisioned Grafana dashboard `hospital-director.json`.
- State: Missions 1 to 5 PASSED and documented (README status table, Entries 5-14). Mission 6 has only the scenario text in the README (Entry 15): five emergency status levels (Good / Warning / Critical / Full / Collapse) to be triggered as alerts from Prometheus metrics. Not implemented yet: no alert rules, no capacity limit on the emergency room, no notification channel.

**Results:** none (review only; no code, configuration or experiment). The Docker stack of the hospital was not running at the time of the review.

---

## Entry 17: Mission 6, priority triage and 30-second telemetry validity: architecture design (no code change)

**Phase / Mission:** Phase 6, Mission 6 (design only; nothing implemented)

**Prompt (written in EN, exact text):**
> In a hospital crisis, a strict FIFO queue can be dangerous. A patient arriving in hemorrhagic shock should not have to wait behind three patients with non-critical injuries simply because they arrived earlier.Ambulance telemetry, such as vital signs and ECG data, is also time-sensitive. Each message must have a 30-second validity window. If it is not processed within that time, it must be treated as stale: discard it or route it to an audit buffer. It must never be processed as current clinical data. So, can you explain the architecture and how i can do this

**Response (summary):**
- Priority: declare the patient rooms with the queue argument `x-max-priority` (small range, e.g. 5) and have the producers set `BasicProperties(priority=N)` from a triage level. The broker then delivers the highest-priority waiting patient first; FIFO is kept only inside one priority level. It works together with `prefetch_count=1` (a large prefetch would hand out low-priority patients before the critical one arrives). A patient already in a doctor's hands is not pre-empted. Queue arguments cannot be changed: the existing rooms must be deleted while empty and redeclared, as in Mission 4. Risk: starvation of low priorities under constant critical load.
- Telemetry: a separate flow, never mixed with patients: routing key `telemetry` -> queue `telemetry.vitals` with `x-message-ttl=30000` and `x-dead-letter-exchange=hospital.audit` -> queue `audit.stale-telemetry`. Expired messages are dead-lettered with `x-death` reason `expired`, so they are kept for audit and never reach the clinical consumer.
- Limit of broker TTL: it counts only time spent waiting in the queue, not network time before the broker nor time in the consumer's hands. The consumer must therefore also check `measured_at` from the message and reject anything older than 30 s with `basic_reject(requeue=False)` (also dead-lettered to the audit buffer, reason `rejected`). Clock skew between ambulance and hospital is a known limitation.
- Separate DLX for audit (stale data) and quarantine (poisoned data), because they mean different things and the Director wants to count them separately.

**Results:** none (design only; no code, configuration or experiment).

---

## Entry 18: Missions 1 to 6, Mermaid diagrams of the architecture evolution (documentation only)

**Phase / Mission:** Phase 6, all missions (documentation)

**Prompt (written in EN, exact text):**
> can you make a diagram of mermaid for each evolution in the misssions @"sujet_de_tp_architecture_asynchrone (1) en-US.md" and leave in a readme call evolution-architecture-diagrams

**Response (summary):**
- Created `evolution-architecture-diagrams.md` at the repo root, with a summary table and one Mermaid diagram per step, using the real names from the code:
  - Before Phase 6: tight coupling of Phase 2 (ramps straight to the doctors, lost marbles).
  - Mission 1: producers -> `hospital.triage` (direct) -> bindings -> `room.standard` / `room.emergency`; Post-it adapter.
  - Mission 2: durable exchange and queues, `delivery_mode=2`, `mandatory=True`, publisher confirms.
  - Mission 3: doctors with `prefetch_count=1` and `basic_ack`, plus a sequence diagram of one message (Ready -> Unacked -> ack, crash -> redelivered).
  - Mission 4: `poison.py`, `basic_reject(requeue=False)`, DLX `hospital.quarantine` (fanout) -> DLQ `room.quarantine`.
  - Mission 5: `/metrics` endpoints (8001, 8002, 8101-8108), `rabbitmq_prometheus` on 15692, Prometheus pull every 5 s, Grafana, and a KPI-to-metric table.
  - Mission 6 (drawn dashed, design only, from Entries 15 and 17): priority rooms (`x-max-priority`), `telemetry.vitals` with `x-message-ttl=30000` dead-lettered to `hospital.audit` -> `audit.stale-telemetry`, `monitor.py` age check, Prometheus alert rules; a priority-ordering diagram and a state diagram of the Good / Warning / Critical / Full / Collapse levels.
- Elements added by each mission are highlighted in green.
- Linked the new file from `README.md` (intro and *Project layout*).

**Results:** all 10 Mermaid blocks were parsed successfully with the `mermaid` library (Node.js + jsdom). Rendering in GitHub was not checked.

---

## Entry 19: Architecture evolution diagrams exported to PDF for the team (documentation only)

**Phase / Mission:** Phase 6, all missions (documentation)

**Prompt (written in EN, exact text):**
> @evolution-architecture-diagrams.md make a pdf with pandoc for be reading by my team mates

**Response (summary):**
- No LaTeX engine is installed, so pandoc could not write the PDF directly. Pipeline used instead (tools installed only in a temporary folder, not in the project):
  1. `mmdc` (mermaid-cli) rendered the 10 Mermaid blocks to SVG images and rewrote the Markdown to reference them.
  2. `pandoc` (3.1.3) converted that Markdown to a standalone HTML page with embedded images and a print stylesheet (A4, one section per page, green headings and tables).
  3. Headless Chrome (puppeteer) printed the HTML to `evolution-architecture-diagrams.pdf` at the repo root, with page numbers in the footer.
- First render: some labels were clipped (font measured differently from the one displayed) and the status-level state diagram was too wide to read. Fixed by forcing the `DejaVu Sans` font in the Mermaid config and drawing the state diagram top-to-bottom in the PDF copy only (the Markdown source is unchanged).

**Results:** PDF generated, 9 A4 pages, about 446 KB, diagrams embedded as vector graphics (zoomable). Pages were checked visually from a screenshot of the print layout. The Mission 2 and Mission 6 flowcharts are wide, so their text is small at 100 % zoom. The links to project files in the PDF are relative and only work next to the repository.

---
