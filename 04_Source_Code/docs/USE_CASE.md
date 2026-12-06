# Use case anchor: UC incident triage (simulated)

**Organisation and domain.** A managed-service provider that runs cloud telephony, meetings, contact-centre,
devices and SIP trunking for enterprise customers (simulated and anonymised).

**Process today.** Tickets arrive by e-mail, portal, chat and phone notes. A level-1 agent reads each ticket,
copies facts into the ticketing tool, picks a category and a severity from the SOP, chooses the owning team and,
for P1, pages the duty manager, then writes the first customer update. A second agent audits a sample of tickets.
Typical pain: free-text tickets with missing facts, severity applied inconsistently (especially the
critical-infrastructure uplift and emergency calling), P1 tickets without an escalation contact, wrong routing,
and first updates that arrive late or promise a fix time. (Figures such as minutes per ticket are for you to
fill in from your own experience; none are invented here.)

**People.** Level-1 service-desk agents, duty managers, NOC voice and collaboration engineers, carrier
operations, device support, account management, and the customers who read the updates.

**Why an LLM with structured output.** Tickets are unstructured, but every downstream step needs fixed fields.
Pydantic contracts make each step checkable: a malformed or rule-breaking answer is detected and counted
instead of passed on. Splitting the work into four prompts keeps each one small, testable and replaceable
with a different model.

**What "correct" means.** The extracted facts match the ticket; the severity, routing and escalation equal what
the SOP prescribes for those facts; the audit finds exactly the violated rules; the customer update follows
the cadence, never leaks internal team names and never promises a fix.

**Workflow.**
```
raw ticket -> p1_extractor -> p2_classifier -> p3_validator -> p4_reporter -> customer update + handover
              (extraction)   (triage)         (audit/amend)    (generation)
```
In the golden set each prompt is evaluated on gold inputs (not on the previous step's predictions), so one
step's error cannot hide another step's quality. Run the chain end to end separately as a shadow test.
