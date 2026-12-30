# Backups and restore drills

A backup that has never been restored is a hope. The goal is a restore that is proven, timed against the RTO, and protected from the same attacker or mistake that would destroy production.

## Strategy: 3-2-1-1-0

- **3** copies of the data (production plus two backups)
- **2** different media or storage systems
- **1** copy offsite (another region or provider)
- **1** copy immutable or offline: write-once storage with a retention lock, or an air-gapped copy
- **0** errors in the last verification (integrity check and restore drill)

Immutability: S3-compatible object storage with object lock in compliance mode prevents deletion or overwrite of backup objects for the retention period, even by administrators. Self-hosted S3-compatible stores support it too, so no paid service is required. Object lock protects against logical deletion, not against losing the storage system itself; keep the offsite and offline copies as well.

## Backup design checklist

- [ ] RPO and RTO defined per service (how much data may be lost, how long recovery may take) and agreed with the owner.
- [ ] Backup frequency meets the RPO; database backups are consistent (native dump or snapshot with write quiescing, plus write-ahead or binary logs for point-in-time recovery when the RPO is minutes).
- [ ] Encrypted at rest with keys stored separately from the backups; the restore procedure says where the key is.
- [ ] Backup credentials can write but not delete; deletion is done by a separate, rarely used identity.
- [ ] Retention policy written down, for example 7 daily, 4 weekly, 12 monthly, 2 yearly, and aligned with the lock period (pruning cannot delete locked objects; set lock retention no longer than the policy needs, or pruning jobs fail).
- [ ] Integrity verification that reads the data, not just the index (for example a backup tool's full data-read check), at least monthly and after any storage incident.
- [ ] Alerts on a failed backup job and on "no successful backup in 2x the interval".
- [ ] Backup and restore procedures live in the repository or runbook, not in someone's head.

## Restore drill

Run monthly for critical data and after every change to the backup setup.

1. **Prepare**: an isolated scratch environment (never restore over production), the runbook, the decryption key access path.
2. **Record a manifest at backup time** so the restored data can be checked independently of the backup tool:
   ```bash
   python3 scripts/restore_verify.py manifest --source /srv/data --out manifest-<date>.json
   ```
3. **Restore** the latest backup (and periodically an older one) with the backup tool into the scratch location; time it from start to usable data.
4. **Verify content and time**:
   ```bash
   python3 scripts/restore_verify.py check --restored /scratch/srv/data --manifest manifest-<date>.json \
     --sample 200 --seed 7 --duration-min 42 --rto-min 60
   ```
   For databases, also start the database on the restored files and run data checks: row counts of critical tables, latest timestamp versus the expected RPO, a few business aggregates.
5. **Exercise the application** against the restored data for a read path and a write path.
6. **Report and clean up**: destroy the scratch copy, file the report, fix what slowed the restore.

Drill report:
```
RESTORE DRILL: <service> <date>
Backup used: <snapshot id, age>
Restore time: <minutes> (RTO <minutes>): MET | MISSED
Data checks: <verified>/<sampled> files, <n> missing, <n> mismatched; DB checks <pass/fail>
Latest record in restore: <timestamp> (RPO <minutes>): MET | MISSED
Integrity check: last full data read <date>: PASSED | FAILED
Immutable copy: lock mode <mode>, retention <days>: verified
Follow-ups: <list with owners>
```

## Pitfalls

- Testing only that the backup job succeeded, never restoring.
- Restore procedure depends on a person, a laptop or a credential that will not be available during the disaster.
- Encryption keys stored only inside the infrastructure being backed up.
- Backups writable and deletable by the same credentials production uses: ransomware deletes both.
- Manifest taken long after the backup: changed files look like corruption.
- RTO measured to "files copied" instead of "service usable again".
