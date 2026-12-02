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

