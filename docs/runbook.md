# Operational Runbook

## 1) Normal Monitoring

- Start monitor: `python -m src.main`
- Verify logs show periodic polling and managed task detection.

## 2) DQ/Test Failure Handling

When critical checks fail:

1. Monitor creates incident.
2. Notification payload emitted (log + optional webhook).
3. RCA summary and recommended fix generated.
4. If downstream progressed, rollback approval is requested.

## 3) Rollback Approval Process

1. Review incident details:
   - Parent task
   - Failed checks
   - Impacted downstream tasks
   - Rollback timestamp and target tables
2. Approve only after confirming business impact and retention.
3. On approval:
   - Time Travel rollback runs for configured tables.
   - Downstream tasks are suspended or in-progress query cancelled.

## 4) Rejected Rollback

If rollback is rejected:

- Incident remains as rollback rejected.
- Use manual remediation and rerun checks.
- Resume suspended tasks manually once green.

## 5) Post-Incident Validation

1. Rerun failed DQ/test bundle.
2. Confirm pass status for critical checks.
3. Resume downstream task chain as needed.
4. Close incident after evidence is captured.

## 6) Troubleshooting

- `SNOWFLAKE_*` missing: monitor fails to connect.
- Time Travel unavailable: retention window may have expired.
- Webhook errors: notification still logged in monitor output.
