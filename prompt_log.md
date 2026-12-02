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
