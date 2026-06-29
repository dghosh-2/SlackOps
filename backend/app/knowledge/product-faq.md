# Product & Support FAQ

## How do customers reset their password?
They use the "Forgot password" link on the sign-in page. The reset email is
valid for 30 minutes. If it expired, they should request a new one.

## What are the supported plans?
- **Starter**: up to 5 seats, community support.
- **Team**: up to 50 seats, email support, SSO add-on available.
- **Enterprise**: unlimited seats, SSO, audit logs, dedicated support.

## How do I escalate a customer bug?
File it in the support tracker with repro steps, then post in `#support-eng`
with the ticket link. Sev1 customer issues (data loss, security) follow the
incident process.

## What is the data retention policy?
Customer data is retained for the life of the account plus 30 days after
cancellation, after which it is permanently deleted. Backups roll off after 35
days.

## Where are the API docs?
Public API docs are at the docs site under `/api`. Rate limits default to 600
requests/minute per token; Enterprise can request higher limits.

## How do refunds work?
Monthly plans can be refunded within 7 days of charge. Annual plans are prorated
on request. Billing questions go to `#billing`.
