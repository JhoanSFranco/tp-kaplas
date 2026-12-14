## prompt 1

I am working on a Distributed Systems Architecture practical assignment about RabbitMQ. I have attached the assignment instructions and a picture of the physical hospital architecture we built using Kapla blocks.

Our physical model uses arrival ramps, a central sorting platform, waiting corridors, reinforced examination rooms and a folded Post-it acting as an adapter. Marbles represent patient messages, and Playmobil doctors represent Python workers.

Analyze the picture and identify the physical components that can be translated into an asynchronous messaging architecture. Distinguish what is actually visible from what is described in the assignment.

We will progressively translate this model into software using RabbitMQ and Python with the pika library, following the five technical missions of Phase 6.

Act as a technical advisor rather than completing the entire assignment at once. Explain the concepts behind each decision and only implement the specific components requested in each mission. Keep the implementation simple, coherent and suitable for an academic practical assignment.

For now, do not generate any code. Focus on understanding the physical architecture.


## prompt 2

Now that we have completed and validated Mission 1, I would like to continue with Mission 2: Fault Tolerance (The Reinforced Ark), following the requirements of Phase 6 in the assignment.



Refer to the previously attached picture of our physical Kapla hospital. During the physical experiment, we reinforced the examination rooms by interlocking the wooden blocks so that the structure could withstand a sudden blow to the table.



However, even if the hospital structure survives the earthquake, we also need to ensure that the patients waiting inside the corridors do not disappear.



In our software implementation, imagine that RabbitMQ suddenly loses power while several patients are waiting to be treated. When the server restarts, I want the same patients to remain in their respective waiting rooms without requiring the reception or ambulance producers to send them again.



During Mission 1, we already configured durable queues and an exchange because of a compatibility issue with our RabbitMQ version. We also introduced publisher confirms and mandatory publishing. Nevertheless, our patient messages are not yet explicitly configured for persistence.



Based on our existing implementation, I would like to investigate the following questions:

- What happens to our exchange, waiting queues and patient messages after an abrupt RabbitMQ shutdown and restart?
- Why is preserving the waiting rooms not necessarily sufficient to preserve the patients inside them?
- What exact RabbitMQ and Python pika settings are required to ensure that patient messages are stored persistently on the hard drive?
- How do publisher confirms contribute to message reliability?
- Does our current Docker configuration preserve RabbitMQ's stored data?
- What is the difference between message persistence and the infrastructure redundancy represented by our reinforced Kapla structure?

Before implementing any changes, perform a baseline experiment using our existing hospital architecture and its test messages.



Record the number of patients waiting in each queue before the shutdown. Simulate an abrupt broker failure, restart the same RabbitMQ container without deleting its stored data, and observe whether the exchange, queues and messages survive.



Do not automatically republish the patients or recreate the topology before inspecting the results, as this would invalidate the experiment.



Explain the observed behaviour and propose the minimum configuration changes required to satisfy Mission 2.



Keep the investigation focused on message persistence. Do not implement a multi-node cluster, worker management, message quarantine or monitoring yet.



Regarding documentation, inspect the two existing Markdown files used for our AI investigation:

- Append this exact prompt to the Markdown file containing our submitted prompts.
- Append this exact prompt, your actual response, the technical explanations and the observed experimental results to the Markdown file containing the complete Prompt Log.

Follow the existing structure, formatting and entry numbering. Preserve all previous entries and do not create duplicate documentation files.



Clearly distinguish expected results from experimentally verified results. If an experiment cannot be executed, document the reason instead of inventing an outcome.

## prompt 3

Based on your previous investigation and the results of our baseline experiment, I would now like to implement the persistence mechanism required for Mission 2: Fault Tolerance.



Returning to our physical Kapla hospital, reinforcing the examination rooms protects the structure itself. However, our software architecture must also protect the patients waiting inside those rooms.



Our objective is to ensure that when RabbitMQ experiences an abrupt shutdown and restarts, the previously published patients remain available in their respective waiting queues.



Implement the minimal changes identified during our previous investigation.



Keep our existing architecture and naming conventions:

- Exchange: hospital.triage
- Queues: room.standard and room.emergency
- Routing keys: standard and emergency
- Producers: reception.py and ambulance.py
- Topology configuration: setup_topology.py
- Shared connection configuration: hospital_common.py

Preserve the decoupling mechanism, the Post-it adapter, publisher confirms and mandatory publishing implemented during Mission 1.



Inspect the existing Python and Docker configuration files before modifying them. Update only the components that require changes to achieve persistence.



For each modification, explain:

- What configuration or Python instruction was changed.
- Why this modification is necessary.
- Which part of the physical hospital it represents.
- What would happen if this configuration were missing.

Once the implementation is complete, repeat the persistence experiment under controlled conditions:

1. Start with a known number of messages in each waiting queue.
2. Publish three standard patients and two emergency patients using the updated producers.
3. Record their identifiers and verify that RabbitMQ has confirmed their publication.
4. Record the number of messages in each queue.
5. Simulate an abrupt RabbitMQ shutdown.
6. Restart the same broker using its existing persistent storage.
7. Inspect the queues before running any producer or topology setup script again.
8. Verify that the same five patients, with their original identifiers and payloads, are still present in their respective queues.

Compare the actual results with those obtained before implementing persistence.



Explain whether the experiment demonstrates message persistence, high availability, or both. Also identify the limitations of our current single-node architecture and clarify whether persistence guarantees protection against every possible failure.



Show me which terminal outputs and RabbitMQ Management Interface screenshots I should include as evidence in the report.



Finally, update our two existing Markdown documentation files:

- Append this exact prompt to the file containing the prompts submitted to the AI.
- Append this exact prompt and your actual response to the complete Prompt Log, including the implementation decisions, relevant code changes, experimental procedure, observed results and conclusions.

Maintain the existing documentation structure and chronological numbering. Do not modify previous entries or invent experimental results.



Keep the implementation limited to Mission 2. We will introduce consumer acknowledgements, load balancing, quarantine and observability in the following missions.

## prompt 4 (Prompt Log Entry 9)

We have completed Mission 1 (Decoupling) and Mission 2 (Fault Tolerance), and I would now like to continue with Mission 3: Load Balancing (The Playmobil Bottleneck), following the requirements of Phase 6 in our Distributed Systems Architecture assignment.

Refer to the previously attached picture of our physical Kapla hospital.

In our physical model, the Playmobil doctors represent the Python workers responsible for treating patients. Each doctor can only handle one patient at a time. If the arrival ramps release too many marbles simultaneously, the doctors become overwhelmed because they cannot process all the patients at once.

We want to reproduce this situation in our RabbitMQ architecture and prevent a worker from receiving more messages than it can handle.

### 1. Understand the problem and the concepts

Before modifying the code, explain how RabbitMQ distributes messages to consumers and how we can control the number of messages delivered to each worker.

Focus particularly on the following concepts, which are mandatory success criteria for this mission:

- `basic_qos(prefetch_count=1)`: Explain how this setting limits the number of unacknowledged messages delivered to a consumer.
- Manual acknowledgements (`auto_ack=False`): Explain why RabbitMQ should wait for the worker to explicitly confirm that a patient has been processed.
- `basic_ack`: Explain how the worker informs RabbitMQ that it has successfully completed its task and is ready to receive another message.

Use our physical hospital as the main analogy throughout your explanation.

Also clarify the difference between messages waiting in a queue, messages delivered but not yet acknowledged, and messages that have been successfully processed.

### 2. Inspect our existing implementation

Before making changes, inspect the existing project files and understand how our current architecture works.

Preserve the naming conventions and components established in the previous missions:

- Exchange: `hospital.triage`
- Queues: `room.standard` and `room.emergency`
- Routing keys: `standard` and `emergency`
- Producers: `reception.py` and `ambulance.py`
- Ambulance adapter: `post_it_adapter()`
- Topology configuration: `setup_topology.py`
- Shared connection configuration: `hospital_common.py`
- Workers: `medecin.py` or the existing worker files.

Preserve the Direct Exchange architecture, message persistence, publisher confirms and mandatory publishing implemented in the previous missions.

Do not unnecessarily rewrite existing components.

### 3. Implement the load-balancing mechanism

Modify or create the necessary Python worker files using the pika library.

The implementation must include:

- `channel.basic_qos(prefetch_count=1)` to limit each worker to one unacknowledged message at a time.
- `auto_ack=False` when registering the consumer.
- `channel.basic_ack(delivery_tag=method.delivery_tag)` after the patient has been successfully processed.

Each worker should simulate a simple medical examination using a short processing delay and print useful information about the patient being treated.

The worker must acknowledge a message only after its processing has completed successfully.

Explain where each instruction belongs in the code and why its position matters.

If a worker fails before acknowledging a message, explain what RabbitMQ does with the unacknowledged message when its channel or connection closes.

Do not introduce Dead Letter Exchanges, Dead Letter Queues or advanced exception-handling mechanisms yet. Those belong to Mission 4.

### 4. Perform an experimental validation

After implementing the changes, guide me through a practical experiment to demonstrate that the workers cannot receive more than one unacknowledged patient at a time.

Use the following test scenario:

1. Start RabbitMQ and configure the existing topology.
2. Start the Python workers.
3. Publish several patients in a short period using the existing producers.
4. Introduce a visible processing delay so that we can observe the workers treating patients individually.
5. Monitor the queues and consumers through the RabbitMQ Management Interface.
6. Observe the Ready and Unacked message counts while processing is taking place.
7. Verify that each worker receives another patient only after acknowledging its previous message.

If appropriate, demonstrate how multiple workers consuming from the same queue can share the workload without changing the producers.

Explain the difference between prefetch limits per consumer and the total number of messages waiting in a queue.

Record the actual experimental results. Do not claim that a test succeeded unless it was executed and verified.

### 5. Document the results

After completing the implementation and experiments, update the two existing Markdown files used throughout our project:

**Markdown file 1 — Submitted Prompts**
- Append this exact prompt as Entry 9.
- Preserve the existing formatting and previous entries.

**Markdown file 2 — Complete Prompt Log**
- Add Entry 9 with the exact submitted prompt.
- Include your complete technical response.
- Document the physical-to-software mapping.
- Explain `basic_qos(prefetch_count=1)`, `auto_ack=False` and `basic_ack`.
- Describe the implementation and relevant code changes.
- Include the experimental procedure and actual observations.
- Record the conclusions and any limitations discovered.

Do not create duplicate Markdown files or overwrite previous mission documentation.

### 6. Scope and working methodology

Act as a technical advisor rather than simply completing the assignment without explanation.

Use our physical Kapla hospital as the conceptual foundation for your decisions.

Keep the implementation simple, coherent and appropriate for an academic practical assignment.

Do not implement Mission 4 (Chaos Engineering), Mission 5 (Observability), monitoring dashboards or additional infrastructure features.

Work progressively: explain the concepts first, inspect the existing implementation, make the necessary changes, and then guide me through the experimental validation.

The final result must demonstrate that our hospital can control the flow of patients by ensuring that each doctor handles only one unacknowledged patient at a time.

## prompt 5 (Prompt Log Entry 10)

I need to do the missions that's why I stash the changes, i'm gonna develop the mission 4 only in this time. Dont check the statsh. So give me the explication again, for this: 

Mission 4 — Chaos Engineering: The Poisoned Marble

Imagine that a black marble represents a toxic message, such as corrupted JSON. Whenever a Python worker receives this message, processing consistently raises an exception.

If the worker repeatedly requeues the message, it can create an infinite processing loop and prevent other patients from being processed properly.

Your challenge:

Explain how to configure RabbitMQ and handle exceptions in Python so that:

A toxic message is removed from its original queue after its first processing failure.

The message is automatically redirected to a separate quarantine area instead of being requeued indefinitely.

Other valid patient messages continue to be processed normally.

Your explanation must cover:

What a Dead Letter Exchange (DLX) is.

What a Dead Letter Queue (DLQ) is.

How to configure the main queues to send rejected messages to the DLX.

How to use basic_reject(requeue=False) or basic_nack(requeue=False) in the Python exception handler.

The difference between acknowledging a successfully processed message, requeuing a message, and rejecting a message without requeueing.

First explain the concepts and proposed solution clearly. Do not modify the code yet. Inspect the existing project architecture before recommending any changes, and preserve the features already implemented in previous missions.

## prompt 6 (Prompt Log Entry 11)

I want a readme that show the validations of the mission (until this moment) from the mission 1 to 4 @"sujet_de_tp_architecture_asynchrone (1) en-US.md"  and @hospital/

## prompt 7 (Prompt Log Entry 12)

We have now reached Mission 5: Observability (The Hospital Director), following the previous missions of our Distributed Systems Architecture assignment.

I would like to approach this mission from a different perspective. Until now, we have been working directly with the physical hospital, watching the marbles move through the corridors and checking how the Playmobil doctors handle patients. However, imagine that I have now been promoted to Hospital Director. I am working in an office upstairs and can no longer see what is happening inside the hospital.

I still need to know whether patients are waiting too long, whether the doctors are keeping up with incoming patients, whether the quarantine room is filling up with poisoned patients, and whether we need to add more doctors to handle the workload.

In other words, I need a way to monitor the hospital in real time without having to inspect RabbitMQ manually.

### 1. Define the most important hospital KPIs

Before implementing anything, help me identify 4 or 5 meaningful KPIs that a Hospital Director should monitor.

I was thinking about the following indicators:

- **Patient throughput:** How many patients are successfully treated over time.
- **Waiting room occupancy:** How many patients are waiting in each specialty queue.
- **Treatment duration:** How long doctors take to process a patient.
- **Quarantine occupancy:** How many poisoned or rejected patients are accumulating in the quarantine room.
- **Doctor workload:** How many doctors are currently working and whether the available workers are sufficient for the incoming workload.

Review these suggestions and tell me whether they are appropriate. For each KPI, explain what it measures and, more importantly, what operational decision I could make based on it.

For example, when should I consider adding another doctor? How can I identify a queue that is growing faster than patients are being treated?

### 2. Design the observability architecture

Based on our existing RabbitMQ hospital architecture, help me design an observability solution using Prometheus and Grafana.

I would like you to explain how the different components work together:

- Python workers expose application metrics.
- Producers expose relevant information about incoming patients.
- Prometheus collects the metrics through its pull-based mechanism.
- RabbitMQ exposes its own internal broker metrics through the `rabbitmq_prometheus` plugin.
- Grafana uses the collected data to display the hospital's operational status.

Also, explain which metrics should be collected directly from RabbitMQ and which ones we need to implement ourselves in Python.

### 3. Choose the appropriate Prometheus metric types

For each KPI, identify whether we should use a Counter, Gauge or Histogram.

Explain why each metric type is appropriate and give examples of the measurements we should expose.

I would particularly like to understand how we can measure patient throughput, queue occupancy and treatment duration without relying on raw application logs.

### 4. Inspect our existing project

Before proposing implementation changes, inspect the current hospital project and understand how Missions 1 to 4 are implemented.

Keep our existing architecture and naming conventions, including:

- Exchange: `hospital.triage`
- Queues: `room.standard` and `room.emergency`
- The quarantine queue introduced in Mission 4.
- Producers: `reception.py` and `ambulance.py`
- Worker implementation: `medecin.py` and any related worker files.
- Topology configuration: `setup_topology.py`
- Shared connection configuration: `hospital_common.py`

Preserve the existing Direct Exchange, persistent messages, publisher confirms, mandatory publishing, prefetch limits, manual acknowledgements and Dead Letter Exchange/Dead Letter Queue mechanism.

Do not rewrite working components unnecessarily.

### 5. Proposed dashboard

Finally, describe how you would organize a Grafana dashboard for someone who manages the hospital rather than develops the application.

Suggest the most useful panels, what each one should display, and which warning thresholds could indicate an operational problem.

For now, focus on the design and technical explanation. Do not modify the code yet.

I want to understand the monitoring architecture and agree on the KPIs before moving to implementation.

## prompt 8 (Prompt Log Entry 13)

Your proposed observability architecture makes sense. I would now like to move forward with the implementation of Mission 5.

The objective is to give the Hospital Director a real-time overview of the hospital without changing the messaging architecture we have developed in the previous missions.

### 1. Implement Python instrumentation

Use the `prometheus_client` library to expose our custom business metrics.

I want to understand how the instrumentation works, so explain the important parts of the implementation as you introduce them.

Please consider the following metrics:

- Total patients successfully treated.
- Number of patients currently waiting in each room.
- Treatment duration.
- Number of poisoned patients redirected to quarantine.
- Number of active doctors.

Use the appropriate Prometheus metric types:

- `Counter` for cumulative events.
- `Gauge` for values that can increase or decrease.
- `Histogram` for measuring treatment duration and calculating latency percentiles.

Instrument the existing `medecin.py` worker and, where appropriate, our producers (`reception.py` and `ambulance.py`).

Expose the Python metrics through an HTTP `/metrics` endpoint so Prometheus can scrape them.

Pay particular attention to the difference between a patient being published, delivered, successfully treated and rejected. We should not count a patient as treated simply because it was received.

Also, avoid introducing unnecessary metrics or labels that could create excessive time-series cardinality.

### 2. Enable RabbitMQ monitoring

I would also like to monitor the broker itself, not just our Python application.

Inspect our existing Docker configuration and enable the `rabbitmq_prometheus` plugin.

Use RabbitMQ's built-in Prometheus endpoint, which should be available on port `15692` in our current configuration.

Explain which useful metrics RabbitMQ already provides, particularly:

- Ready messages.
- Unacknowledged messages.
- Number of consumers.
- Message publish, delivery and acknowledgement rates.
- Queue-level activity.

Avoid duplicating broker metrics in Python if RabbitMQ already exposes them reliably.

### 3. Configure Prometheus

Create or update the Prometheus configuration so that it collects metrics from:

- The Python application.
- RabbitMQ's Prometheus endpoint.

Explain how the scrape configuration works and how frequently metrics should be collected for our practical assignment.

Make sure the targets and ports match our actual Docker and Python configuration.

### 4. Design the Grafana dashboard

Now I want to be able to open Grafana and understand the hospital's health at a glance.

Create an executive dashboard with panels for:

1. **Patient throughput:** patients successfully treated per minute.
2. **Waiting room occupancy:** Ready messages in `room.standard` and `room.emergency`.
3. **Treatment latency:** average treatment duration and a useful percentile such as p95.
4. **Quarantine:** number of poisoned patients accumulating in the quarantine queue and their rejection rate.
5. **Doctor capacity:** active consumers/doctors compared with the current workload.

For each panel:

- Choose an appropriate Grafana visualization.
- Provide the PromQL query.
- Explain what the panel tells the Hospital Director.
- Suggest reasonable warning thresholds and explain what operational decision they should trigger.

I would particularly like to see how `rate()` and `histogram_quantile()` work in practice.

If possible, generate an importable Grafana dashboard JSON rather than only describing the panels.

### 5. Validate the complete monitoring pipeline

Once everything is configured, guide me through a practical validation.

I would like to:

1. Start the RabbitMQ, Prometheus and Grafana services.
2. Start the instrumented Python workers.
3. Publish standard and emergency patients.
4. Observe the metrics changing as patients arrive and are treated.
5. Introduce a poisoned patient and verify that the quarantine metrics reflect the event.
6. Observe the waiting room occupancy and treatment duration in Grafana.
7. Add another doctor and verify that the monitoring dashboard reflects the increased capacity.

Use actual experiments to verify that the metrics are being collected correctly. Do not invent successful results or screenshots.

### 6. Explain the concepts and document the work

Throughout the implementation, explain the following concepts in a practical way:

- Python instrumentation with `prometheus_client`.
- Prometheus Counter, Gauge and Histogram.
- The pull-based monitoring model.
- The `/metrics` HTTP endpoint.
- The `rabbitmq_prometheus` plugin.
- Prometheus scrape targets and intervals.
- PromQL, especially `rate()` and `histogram_quantile()`.
- Grafana panels and dashboards.

Use the hospital analogy to explain how these components work together.

Finally, update our existing Prompt Log and submitted prompts file, following their current structure and chronological numbering.

Document the exact prompt, your technical explanations, implementation changes, configuration files, PromQL queries, validation procedure, actual results and any limitations.

Preserve all previous entries and do not create duplicate documentation files.

### 7. Important implementation constraints

- Inspect the actual project files before making changes.
- Preserve all functionality from Missions 1 to 4.
- Do not unnecessarily rewrite existing producers, workers or topology.
- Do not assume that a quarantine queue or monitoring configuration exists without checking the current implementation.
- Keep the solution simple and appropriate for an academic practical assignment.
- Work incrementally and explain important decisions.
- Do not claim that a metric, endpoint, dashboard or experiment works until it has actually been tested.

The final objective is to let me manage the hospital from my office using Prometheus and Grafana, making operational decisions based on real data rather than assumptions.

## prompt 9 (Prompt Log Entry 13, follow-up while the experiment was running)

Follow

## prompt 10 (Prompt Log Entry 14)

[screenshot of the Grafana dashboard attached]
put this in the readme as proof:

## prompt 11 (Prompt Log Entry 15)

For the mission 6 scenario:  put in the readme word by word , whiout changing anything: 

For example, the system could detect when the standard queue starts getting overloaded or when the emergency queue receives an unusually high number of requests. Instead of having to constantly check the dashboard, the director would be notified when the hospital's situation changes.

I was thinking of having different status levels for the emergency department:

Good: The emergency queue is under control and doctors can handle incoming patients.

Warning: The number of incoming emergency requests is increasing, and the queue is starting to grow.

Critical: The queue is growing faster than doctors can treat patients, and waiting times are becoming too high.

Full: The emergency department has reached its defined capacity.

Collapse: The system is no longer able to handle the incoming workload properly, and immediate attention is required.

These alerts could be triggered automatically using the metrics collected by Prometheus and displayed in Grafana. This would give the director a quick overview of the hospital's situation and help identify problems before they become more serious.

## prompt 12 (Prompt Log Entry 16)

I need that you check the actual architecture and explain me again what I do in this project and give a summary of what is the current state.

## prompt 13 (Prompt Log Entry 17)

In a hospital crisis, a strict FIFO queue can be dangerous. A patient arriving in hemorrhagic shock should not have to wait behind three patients with non-critical injuries simply because they arrived earlier.Ambulance telemetry, such as vital signs and ECG data, is also time-sensitive. Each message must have a 30-second validity window. If it is not processed within that time, it must be treated as stale: discard it or route it to an audit buffer. It must never be processed as current clinical data. So, can you explain the architecture and how i can do this

## prompt 14 (Prompt Log Entry 18)

can you make a diagram of mermaid for each evolution in the misssions @"sujet_de_tp_architecture_asynchrone (1) en-US.md" and leave in a readme call evolution-architecture-diagrams

## prompt 15 (Prompt Log Entry 19)

@evolution-architecture-diagrams.md make a pdf with pandoc for be reading by my team mates
