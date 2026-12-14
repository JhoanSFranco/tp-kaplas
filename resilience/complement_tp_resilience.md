# &nbsp;Complementary Module: Advanced Resilience, Cyber-Physical Attacks & Fault Tolerance

## Course: Architecture of Distributed Systems: RabbitMQ, From Physics to Code

This labs extension sharpens the focus on **systemic resilience**, **maritime/critical infrastructure cybersecurity**, and **adversarial chaos engineering**, maintaining the strict pedagogical rule: *every software distributed pattern must first be built, broken, and validated in the tangible physical world before entering code or AI prompting*.

---

## Extension Phase A: Vital Priority and the Ticking Clock (Priority Queues & Message TTL)

### Context & Medical Rationale

In a critical hospital under crisis conditions, strict FIFO is dangerous: a patient arriving in hemorrhagic shock cannot wait behind three patients suffering from benign sprains simply because they arrived two minutes earlier. Furthermore, emergency data is perishable: telemetry from an ambulance (vital signs, ECG) has a strict validity window (Time-To-Live). If not processed within 30 seconds, stale telemetry must be discarded or routed to an audit buffer, not acted upon as fresh data.

### 1\. The Middleware Concept

In RabbitMQ, this physical mechanism maps directly to:

* **Priority Queues (`x-max-priority`):** Configuring a queue with priority levels (e.g., 0 to 10). Urgent messages published with `priority=9` skip ahead of standard messages (`priority=1`) directly in the broker’s internal binary heap.  
* **Per-Message and Per-Queue TTL (`x-message-ttl`):** Defining an expiration timeout in milliseconds. Expired unread messages do not vanish silently; they are evicted and automatically rerouted to a **Dead Letter Exchange (DLX)** configured with an expiration routing key.

### 2\. Your Prompt Challenge&nbsp;

> **Rule Reminder:** Do not ask for RabbitMQ priority code. Describe your physical kinetic seesaw and the trapdoor timeout to your AI.

> **Concepts the AI must explain to you (Success Criteria):**

> - Declaration of `x-max-priority` argument on `queue_declare`.  
> - Publishing with `pika.BasicProperties(priority=..., expiration=...)`.  
> - The trade-offs of priority queues on broker RAM and CPU scheduling.  
> - Dead-lettering due to message expiration (`x-dead-letter-exchange` combined with `x-dead-letter-routing-key`).

---

## Extension Phase B: The Replay Attack & Consumer Idempotence

### Context & Cybersecurity Rationale

In hostile networks (tactical naval links, compromised hospital Wi-Fi, unstable cellular networks), delivery guarantees are almost always **at-least-once**, never *exactly-once*. A network hiccup during an acknowledgment signal (`basic_ack`) causes the broker to re-deliver a message that was already executed. If an attacker intentionally intercepts and re-injects past valid messages (Replay Attack), a patient might receive a double dose of insulin or an automated defibrillator trigger twice.

### 1\. The Adversarial Challenge (The Ghost Patient Injection)

1. **The Attack:** While the doctor (Playmobil) is busy setting aside a treated marble into the "Discharged" box, an attacker (the instructor or partner) picks up the exact same marble and surreptitiously drops it back into the main intake ramp.  
2. **The Vulnerability:** The doctor Playmobil, having no memory of previous marbles, picks it up, inspects it, and registers it as a new admission. The hospital database now has duplicate medical acts for the same patient event.

### 2\. The Remediation Challenge (The Physical Audit Ledger)

1. **The Physical Tag:** Every marble must have a distinct identifier (a small numbered sticker or unique color-dot pattern).  
2. **The Memory Pad (Deduplication Cache):** Place a mini Post-it note pad next to the Playmobil doctor.  
3. **The Protocol:** Before accepting a marble, the doctor Playmobil must cross-reference its number against the Post-it pad:  
   * If the number is already recorded, the doctor immediately drops the marble into a "Discarded Duplicates" bin *without processing it* and sends an immediate ACK to the network.  
   * If the number is unseen, the doctor records it, processes the patient, and ACKs the broker.

### 3\. The Middleware Concept

In distributed systems programming, network retries and rogue injections demand that all consumers be **idempotent**:

* **Message De-duplication Pattern:** Generating a deterministic, unique UUID (`message_id`) or business key at the producer.  
* **Distributed State / Deduplication Store:** The consumer checks an in-memory datastore (such as Redis with a short TTL, or a local SQLite ACID table) before executing the business logic.  
* **The "At-Least-Once" Reality:** RabbitMQ guarantees that messages will not be lost, but cannot prevent duplicates if the network crashes between message processing and `basic_ack`. Idempotency shifts responsibility from the broker to the consumer code.

### 4\. Your Prompt Challenge (Mission 4ter)

> **Concepts the AI must explain to you (Success Criteria):**

> - Generation and inspection of `pika.BasicProperties(message_id=..., correlation_id=...)`.  
> - Implementation of an idempotent consumer pattern using an atomic lookup/set cache (e.g., Redis `SET NX` or Python `set()` with LRU eviction).  
> - Handling race conditions when concurrent Playmobil workers receive duplicate messages simultaneously.

---

## Extension Phase C: Eavesdropping, Tampering & Segregated Enclaves (mTLS & Network Segmentation)

### Context & Threat Model

Hospital infrastructure is subjected to strict regulatory standards (e.g., HIPAA, GDPR, NIS 2). Network cables run through shared conduits. An attacker tapping the wire can inspect clinical telemetry or inject tampered routing labels to misdirect emergency patients to closed departments.

### 1\. The Construction Challenge (The Opaque Physical Tunnel & Border Control)

1. **The Cleartext Vulnerability:** Observe that anyone sitting around the table can read the color and path of any rolling marble.  
2. **The Cryptographic Enclave (The Kapla Vault):** Encase the entire transit corridor—from the triage tray to the doctors' arches—inside an enclosed roof of interlocking Kapla blocks. No marble should be visible or touchable from the outside while in transit.  
3. **The Physical Border Check (Client Certificate Validation):** At the entrance of the tunnel, build a gate where the marble must be validated by a designated sentry Playmobil (holding a special token) before being allowed into the covered conduit.

### 2\. The Middleware Concept

* **Encrypted Transports (AMQPS / Port 5671):** Wrapping TCP communication in TLS to prevent packet sniffing on the wire.  
* **Mutual Authentication (mTLS):** Verifying not only the broker's identity with the client, but forcing every producer and worker to present a valid X.509 client certificate signed by the Hospital Internal Certificate Authority (CA).  
* **VHost & User Isolation:** Segmenting RabbitMQ into isolated virtual hosts (`/pediatrics`, `/trauma`, `/telemetry`) with granular read/write permissions mapped to certificate Common Names (CN).

### 3\. Your Prompt Challenge&nbsp;

> **Concepts the AI must explain to you (Success Criteria):**

> - Configuration of RabbitMQ TLS listeners (`ssl_options.cacertfile`, `certfile`, `keyfile`, `verify_peer`).  
> - Python `ssl.SSLContext` setup with `pika.ConnectionParameters(ssl_options=...)`.  
> - Creation and authorization of dedicated RabbitMQ Virtual Hosts (`vhosts`) and permission regexes (`set_permissions`).

&nbsp;