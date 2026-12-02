# Course: Architecture of Distributed Systems: RabbitMQ, From Physics to Code

**Project Background:** You have been tasked with designing the load-balancing architecture for a hospital. A critical hospital system does not operate strictly on a “first-in, first-out” (strict FIFO) basis from start to finish. A patient arriving for a life-threatening emergency must be prioritized over a patient coming in for a sprain. Furthermore, the network is inherently hostile, load spikes are unpredictable, and servers (the doctors) can crash at any moment.

**Your mission:** Before writing a single line of Python code or configuring any commande of the RabbitMQ broker, you must physically model and validate your architecture using Kapla blocks (the infrastructure), marbles (the messages/patients), Playmobil figures (the processes/workers), and a Post-it notes (the glue code). 

You’ll only move on to coding once your mockup has survived the crash tests of Chaos Engineering !

---

## Phase 1: Aesthetics vs. Resilience (The SPOF)

**The Construction Challenge:** Build  a hospital entrance and two exam rooms in the form of two independent arches, as minimalist as possible (in a “Japanese-style” design with four slender vertical pillars supporting a rectangular roof). 

Be as neat as possible and do not hesitate to be "smart" and "elegant" !

There is though one physical contraint: due to the presence of rats, the entry point of the hospital should be on a 2 layer ground.


## The outside revelator:
I suggest you picture your KAPLA infrastructure and submit it to your favorite IA: Ask her how your architecture is resilient ? "nice" etc....



**The Crash Test (The Earthquake):** The instructor will strike your table hard (simulating a micro-network outage or the restart of a Docker container). Your arches will collapse.
*   **The Middleware Concept:** Your architecture is a *Single Point of Failure* (SPOF). The lack of physical chaining means there is no redundancy.
*   **Remediation:** Rebuild the exam rooms by interlocking the Kapla blocks on each floor to create a massive, unified structure. In RabbitMQ, this corresponds to setting up a **cluster** and **quorum queues** to ensure high availability (HA).

---

## Phase 2: Tight Coupling and the Saturation Attack

**The construction challenge:** Build two arrival ramps that lead *directly* under the main gate to the doctors’ arches. 
1.  A gently sloping ramp (standard traffic).
2.  A very steep ramp (ambulances, absolute emergencies).

*Pay attention to network quality (SLA):* If your marble falls into a hole on the ramp, it’s a packet loss (dropped message). If it bounces off steps, that’s jitter. Smooth out your network!

**The Crash Test (Traffic Spike / Denial of Service):** Drop a whole handful of marbles all at once down the steep slope. The kinetic energy will hit your arches with full force. Even if they hold up, the marbles will still bounce and scatter across the floor.

*   **The Middleware Concept:** This is a strong coupling (*point-to-point*). You’ve just saturated the processor’s RAM with an unregulated load spike. Messages are lost because the server lacks a *buffer* to absorb the impact.

## The outside revelator:

Check with your AI and camera on the expected properties....

---

## Phase 3: The Sorting Chamber (Decoupling  and  Rate Limiting)

To save the hospital, we need to break the direct coupling between the source and the doctor by introducing an API Gateway and a Message Broker.

**The Construction Challenge:**
1.  **The Funnel (Rate Limiting):** At the bottom of the ramps, tighten the Kapla blocks to force the marbles to pass one at a time ( *Traffic Shaping*).
2.  **The Platform (The Exchange):** Build a large, flat, neutral surface at the exit of the funnel. 
3.  **The Nurse (The Router):** A student stands at the platform. They receive the marbles, read their colors, and must push them toward the correct waiting rooms. 
4.  **The Urban Planning Constraint (90° Angle):** The ambulance ramp must be at a 90° angle (perpendicular) to the sorting platform. The marble risks crashing into the opposite wall at full speed.
5.  **The Post-it (The Adapter):** You are allowed only one Post-it. Fold it and stick it in the 90° turn to create a curved slide that catches the red marble and gently guides it onto the sorting tray. This is the **Glue Code** (or *Adapter Pattern*), which converts the format from the ambulance’s legacy system to the main frictionless system.

---

## Phase 4: Queues (Message Ordering  and FIFO)

The nurse cannot push patients directly under the arch: if the doctor is busy, the patient is lost. Waiting rooms are needed.

**The construction challenge:** Build a corridor (a Queue) between the triage tray and each arch. 
*   **Strict FIFO Constraint:** Overtaking is physically prohibited. The order of arrival must be guaranteed. The corridor must be *exactly* one marble wide to enforce a strict single-file line.

**The Crash Test (Famine &amp; Backpressure):** Send a continuous stream of marbles down the gentle ramp, and a single marble down the steep ramp. If the doctor is slow, the corridor will overflow. 
*   **The Middleware Concept:** If the nurse is overwhelmed, she must block the funnel’s outlet with her hand. This is **Backpressure**. If a massive flow monopolizes the system and blocks the other, this is **Starvation**. Separating the flows into distinct queues helps protect emergency cases.

---

## Phase 5: Playmobil and the Message Lifecycle

Up to this point, the arch (the infrastructure) and the doctor (the code) were conflated. Let’s separate the hardware from the software.

**The Construction Challenge:** Place a Playmobil figure under each arch. The Kapla blocks are your RabbitMQ cluster. The Playmobil figure is your Python script  ``medecin.py` ` (the Worker). It’s the Playmobil figure that catches the marble as it exits the tunnel, holds it for a few seconds, and then sets it aside.

**The Crash Test (The Unacknowledged Message):**
1. A marble rolls out of the tunnel. The Playmobil figure catches it in its hands.
2. Give the Playmobil figure a flick to make it fall to the side, *without touching the Kapla arch*.
*   **The Middleware Concept:** The Python code just crashed (Exception), but RabbitMQ (the Kaplas) is working fine. What happens to the marble the Playmobil figure was holding? In RabbitMQ, as long as the Worker hasn’t sent the acknowledgment signal (**`basic_ack`**), the message isn’t deleted. If the network connection drops, RabbitMQ retrieves the message and puts it back at the front of the queue.

*Bonus Test (Scale-Out):* If the queue is too long, simply add a second Playmobil figure under the same arch. RabbitMQ will automatically use *round-robin* (fair load balancing) between the two processes.

---

## Phase 6: AI Investigation and Prompt Log (Engineering Work)

Your physical model is robust. You must now translate it into a software architecture. Artificial Intelligence (Gemini, Claude, ChatGPT...) is your technical architect. 

**Rule of the Game:** Never ask the AI, “Give me the RabbitMQ code for a hospital.” Describe your physical manipulations with the Kapla blocks to it, and ask it to translate them conceptually and then technically into Python ( `pika` library ). Document your requests and the responses in your *Prompt Log*.
When you prepare your written outcome, include copy of the screen and other elements of your choice.
You can submit of course pictures to your favorite AI.... so to produce an RabbitMQ architecture... and more if you dare.


### Mission 1: Decoupling (The Triage Nurse)
*   **The physical scenario:** You’ve built a central tray. The ambulance (the producer) places the marble on the tray without knowing where the exam rooms are. The nurse reads the color (the label) and pushes the marble down the correct corridor.
*   **Your Prompt Challenge:** Explain this routing mechanism to the AI. Ask it how to prevent the producer from writing directly into a queue, and how to configure this “central tray” so that it routes messages based on their specialty.
*   **The concepts the AI must explain to you (Success Criteria):**`Direct Exchange` (or `Topic Exchange`), `Routing Key`, and the mechanism described  at`Binding`.

### Mission 2: Fault Tolerance (The Reinforced Ark)
*   **The Physical Situation:** Your hospital can now withstand a blow to the table (server reboot). But if the server reboots, the RAM is cleared and the marbles disappear.
*   **Your Prompt Challenge:** Explain to the AI that you want the patients (messages) in your waiting rooms to survive an abrupt power-off and restart of the RabbitMQ server. Ask it for the exact Python settings to ensure full persistence on the hard drive.
*   **The concepts the AI must explain to you (Success Criteria):**`durable=True` (for the queue) and `delivery_mode=2` (for the message).

### Mission 3: Load Balancing (The Playmobil Bottleneck)
*   **The physical scenario:** If the ramp dumps all its marbles at once, the Playmobil (the doctor’s script) gets buried and the program crashes. It can only process one marble at a time and must place it down before picking up another.
*   **Your Prompt Challenge:** Ask the AI how to impose a strict limit on the RabbitMQ router so that it distributes only one message at a time to your  Python *Worker*, and how the *Worker* signals that it has finished its work to receive the next one.
*   **The concepts the AI must explain to you (Success Criteria):**`basic_qos(prefetch_count=1)` and the manual acknowledgment mechanism `basic_ack`.

### Mission  4: Chaos Engineering (The Poisoned Marble)
*   **The scenario:** A black marble (corrupted data) arrives. The Playmobil figure tries to read it, fails (code error), falls over, and drops the marble. RabbitMQ picks up the marble, restarts the Playmobil figure, gives it the black marble again, and the Playmobil figure crashes again... This is an infinite loop that paralyzes the queue.
*   **Your Prompt Challenge:** Ask the AI how to handle a “toxic” message (e.g., corrupted JSON) that consistently causes an exception in the Python code. How can you configure RabbitMQ so that this message is permanently removed from the main queue and sent to a quarantine zone after its first failure, without paralyzing the other “patients”?
*   **Concepts the AI must explain to you (Success Criteria):**`Dead Letter Exchange (DLX)`, `Dead Letter Queue (DLQ)`, and the use of `basic_reject(requeue=False)` or `basic_nack` in the Python exception.

### Mission 5: Observability (The Hospital Director's Control Room) 

* **The physical scenario:** You have been promoted to Hospital Director. You are no longer standing next to the Kapla table. You are in your office upstairs and can no longer watch the marbles or the Playmobil figures directly. Yet you must know, in real time, whether waiting rooms are overflowing, whether poisoned marbles are piling up in quarantine, whether doctors are slowing down, and when it is time to hire another Playmobil (*scale-out*). 
* **Your management decision (Before prompting):** Select **3 to 5 key metrics** that matter most to you as the Hospital Director (e.g., patients treated per minute, current waiting room occupancy per specialty, treatment latency, DLQ rejection rate) and explain *why* each metric supports a concrete operational decision.
* **Your Prompt Challenge:** Describe your "blind office" problem and your chosen KPIs to the AI. Ask it to help you design the observability pipeline across three layers: 
	1. Map each hospital KPI to the right **Prometheus metric type** (numerical time-series, rather than raw text logs). 
	2. Instrument your Python `doctor.py` worker (and producer) so it exposes your custom business metrics to Prometheus, alongside RabbitMQ's built-in broker metrics. 
	3. Write the **PromQL** queries and design a **Grafana dashboard** (panel types, warning thresholds, and/or exportable dashboard JSON) that gives you an executive view of hospital health. 
* **The concepts the AI must explain to you (Success Criteria):** Python instrumentation with `prometheus_client`, Prometheus metric primitives (`Counter`, `Gauge`, `Histogram`), the pull-based `/metrics` endpoint, the `rabbitmq_prometheus` plugin, and core `PromQL` queries (such as `rate()` or `histogram_quantile()`) driving Grafana panels. 
* **Deliverables:** Your instrumented Python code exposing `/metrics`, your Grafana dashboard (screenshots, panel configuration, or JSON export with its PromQL queries), and your documented iterations in the *Prompt Log*.


### Mission  6 : Your free imagination
*   Create a scenario with actors, communication architecture ...and anything you want in order to highlight a strong feature of your hospital ! be innovative and reign-free...

