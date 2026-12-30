# Runbook: <service or alert name>

| Field | Value |
|---|---|
| Owner | <named person, role with contact, or named rotation> |
| Last verified | <YYYY-MM-DD> |
| Review cadence | <for example quarterly and after every SEV1/SEV2> |
| Monitored files | <deploy config, CI workflow, schema or migrations, runtime config this runbook depends on> |
| Severity tier | <SEV level this runbook usually handles> |
| Related | <alert definitions, parent SOP, postmortems> |

## Quick checklist

Mirror the section numbers so a responder under stress can track progress without reading everything.

- [ ] 1. Declare severity and open the incident channel
- [ ] 2. Check service health and recent deploys (section 3)
- [ ] 3. Roll back if a recent deploy is suspect (section 4, step 2)
- [ ] 4. Post the first status update (section 6)
- [ ] 5. Escalate if unresolved after <N> minutes (section 7)

## 1. Overview and impact

- **What the service does:** <one paragraph>
- **Dependencies:** <databases, queues, external APIs>
- **Impact questions:** Which users are affected? What share of traffic? Any financial or data impact? What is the blast radius?

## 2. Detection

| Alert | What it means | First response | Severity |
|---|---|---|---|
| `<metric> > <threshold> for <window>` | <user-visible effect> | <first command or check> | <SEV> |

Dashboards: <links to the panels responders open first>

## 3. Triage (first 5 minutes)

| Symptom | Likely cause | Go to |
|---|---|---|
| All requests failing | service down | step 1 |
| High latency | database or dependency | step 3 |
| Partial failures | code path or data issue | step 4 |

## 4. Procedures

### Step 1: Check service health

- **Owner:** <named rotation>
- **Duration:** 2 minutes
- **Success:** <for example: health endpoint returns HTTP 200 and all instances report Running>
- **Failure:** <for example: health endpoint returns 5xx or any instance restarts in a loop>
- **Rollback:** read-only, no rollback needed
- **Escalation:** <named person or rotation>

Prerequisites: <CLI configured, context or credentials pointing at the right environment>

```bash
<command>
```

Expected output: <what success looks like>. If this fails: <the fix for the prerequisite, or where to go>.

### Step 2: Roll back the last deploy

- **Owner:** <named rotation>
- **Duration:** 5 minutes
- **Success:** <for example: rollout status reports the previous revision available and error rate back under the alert threshold>
- **Failure:** <for example: rollout does not complete within 5 minutes>
- **Rollback:** redeploy the revision that was rolled back
- **Escalation:** <named person or rotation>

```bash
<rollback command>
<status command>
```

Expected output: <...>. If this fails: <...>.

### Step 3: Destructive operation (dry count first)

- **Owner:** <named person>
- **Duration:** 5 minutes
- **Success:** <for example: the dry count returns fewer than 50 rows, then the execute statement affects the same number>
- **Failure:** <for example: the count exceeds the threshold, or the execute count differs from the dry count>
- **Rollback:** cannot be rolled back, escalate to <named person> before executing
- **Escalation:** <named person>

```sql
-- DRY RUN: count what will be affected. Continue only if the count is below <threshold>.
SELECT count(*) FROM <table> WHERE <condition>;

-- EXECUTE only after the dry count was checked:
<destructive statement with the same WHERE clause>;
```

## 5. Verification and rollback

- Health: <command and expected result>
- Error rate back under threshold: <query and expected value>
- Latency back under threshold: <query and expected value>
- Smoke test of the critical flow: <command>
- Full rollback paths: <deploy rollback, migration rollback, feature flag off>

## 6. Communication

Roles: the incident lead coordinates the fix; a separate communicator posts updates and answers stakeholders.

Status update, every 15 minutes even when nothing changed:

```
Status: Investigating | Mitigating | Monitoring | Resolved
Impact: <what is broken, who is affected, share of traffic>
Now: <what we are doing>
Next update: <time>
```

## 7. Escalation matrix

| Condition | Escalate to | Contact | Within |
|---|---|---|---|
| Unresolved after <N> minutes at SEV1 | <engineering manager rotation> | <contact> | <minutes> |
| Data breach suspected | <security on-call> | <contact> | immediately |
| Customer communication needed | <support lead> | <contact> | <minutes> |

## 8. Failure modes of this runbook

The two or three most common ways this procedure gets stuck, each with its own recovery:

- **<failure mode>:** <detection signal>. Recovery: <steps>.

## 9. After the incident

- Write the postmortem (link it here) and update this runbook from its action items.
- Update "Last verified" after the next dry run.
