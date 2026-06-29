# On-call & Escalation

## How the rotation works
On-call rotates weekly, handing off Monday at 10am. The schedule lives in the
paging tool; the current on-call is also pinned in `#engineering`.

## Escalation policy
1. Primary on-call is paged first and has 5 minutes to acknowledge.
2. If unacknowledged, the secondary on-call is paged.
3. After 10 minutes with no ack, the engineering manager is paged.

## What warrants a page?
Pages are for Sev1/Sev2 only: outages, data loss, security events, or anything
actively impacting customers. Everything else is a ticket or a Slack message
during working hours.

## Swapping shifts
Arrange swaps directly with a teammate, then update the schedule in the paging
tool. Notify `#engineering` so people know who to contact.

## On-call expectations
- Acknowledge pages within 5 minutes during your shift.
- Keep a laptop and stable internet reachable.
- Hand off open issues in the weekly handoff thread.
