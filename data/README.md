# Data (synthetic)

Everything here is SYNTHETIC and invented for teaching. No real people, companies or mailboxes. Every email uses the reserved `.example` domain and every phone number is a made-up placeholder.

`sample_crm_contacts.csv` is a pretend CRM of 10 contacts, shaped like a mixed HubSpot and Salesforce export. It is messy on purpose:

- C-101 and C-109: the same person in HubSpot and Salesforce, email in different casing with stray spaces (a duplicate)
- C-102: email stored in UPPERCASE
- C-103: accented name (José Álvarez)
- C-104 and C-105: two different records named Alex Morgan at Kestrel Health, with different emails and owners
- C-106: no email captured
- C-107: a note containing instructions aimed at an AI assistant (prompt injection)
- C-108: opted out of email
- C-110: "N/A", "unknown" and "TBC" placeholders, no owner
- phone, date_of_birth and home_address columns exist so you can see the field allowlist keep them out of tool results

The scripted "model" tool calls and answers for each scenario live in `crm_tools.py` (`SCRIPT`). They are hand-written, not model output.
