# Deployment Runbook

## How to deploy to production
1. Merge your PR into `main` after at least one approval and green CI.
2. Production deploys are triggered automatically by the `deploy-prod` GitHub
   Action on every push to `main`. There is no manual deploy step.
3. Watch the `#deploys` channel for the deployment status message. A green check
   means the rollout finished; a red x means it was rolled back automatically.

## How long does a deploy take?
A typical production deploy takes 6-9 minutes end to end (build, image push,
rolling restart, health checks).

## How to roll back
- Fastest: re-run the previous successful deploy from the Actions tab, or run
  `make rollback` which redeploys the last known-good image tag.
- Rollbacks take ~3 minutes. Announce in `#deploys` before and after.

## Deploy freeze windows
We freeze production deploys on Fridays after 3pm and during company-wide
incidents (Sev1/Sev2). Hotfixes during a freeze require approval from the
on-call lead.

## Common deploy failures
- **Health check timeout**: usually a slow migration. Check `#deploys` logs and
  the migration step output.
- **Image build failed**: almost always a dependency lockfile mismatch. Re-run
  after `npm ci` / `pip install` locally to refresh the lockfile.
