# Data Handling Statement

All data in this project is synthetic. The use case is incident triage for a managed unified-communications
(UC) provider (cloud telephony, meetings, contact centre, devices, SIP trunking). No real customer ticket, call
record, user, company or carrier was used. Ticket texts, tenant references (TNT-0000 style), ticket ids (UC-000000
style) and error codes were written by hand to follow the schema and business rules of a real service desk, so
the structure is realistic while no PII, client name, financial figure or secret exists in the repository. Office
locations that appear in tickets (for example "Manchester") are generic place names, not customer sites. Because
the data is synthetic and contains nothing confidential, it can be processed on Google Colab or a hosted
open-weight endpoint. The triage SOP in the prompts is a simulation of such a process, not an actual company
policy. `check_submission.py` scans the golden set and prompts for e-mail addresses, long digit runs and
ID-like patterns as a last guard.
