# Incident Response

## Severity levels
- **Sev1**: full outage or data loss. Page the on-call immediately.
- **Sev2**: major feature broken for many users, no workaround.
- **Sev3**: minor or degraded functionality with a workaround.

## How to declare an incident
1. Post in `#incidents` with the severity and a one-line summary.
2. Type `/incident open` to spin up a dedicated incident channel.
3. The on-call engineer becomes the Incident Commander (IC) by default.

## Roles during an incident
- **Incident Commander**: coordinates, owns comms, makes the call to roll back.
- **Comms lead**: posts updates to `#incidents` every 15 minutes.
- **Scribe**: keeps a timeline for the postmortem.

## After the incident
- Resolve the incident channel with `/incident close`.
- A blameless postmortem is due within 3 business days, owned by the IC.
- Action items go into the engineering tracker tagged `postmortem`.

## Who do I contact?
The current on-call rotation and the escalation policy live in the
"On-call & Escalation" runbook. For anything customer-facing, also loop in the
support lead.
