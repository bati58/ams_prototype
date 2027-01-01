# Phase 14 private deployment rehearsal

Use fictional test records until the university has approved release. The classroom launcher and standalone file are separate demonstrations. The private service runs one Waitress process and a Caddy gateway. The single process owns sessions, reset links and background jobs. Do not run replicas against the same SQLite directory. The container configuration has not been exercised on Linux in this workspace.

## Prepare the Linux host

Use an x86-64 Linux host with Docker Compose, a public DNS name, a certificate chain and its matching private key. The image includes the existing x64 Linux bcrypt wheel. Arrange a separate protected backup filesystem and an independent monitoring host. Provide these environment variables to Compose. Use a bare DNS name without a port for the public gateway.

```sh
export AMS_HOST=ams.example.edu
export AMS_RECORDS=/srv/ams/records
export AMS_BACKUPS=/mnt/ams-backup/snapshots
export AMS_CERTS=/etc/ams/tls
```

Mount the backup filesystem first. Make the two data directories writable only by UID and GID 10001. Keep the TLS material readable only by the gateway. Mount `fullchain.pem` and `privkey.pem` together. Keep all three host paths outside the source tree. Use an empty private records directory for initialisation. Never mount `actor-data` or a classroom backup.

Run from the extracted project root.

```sh
docker compose -f deploy/compose.yaml config --quiet
docker compose -f deploy/compose.yaml build app
docker compose -f deploy/compose.yaml run --rm --no-deps gateway caddy validate --config /etc/caddy/Caddyfile
docker compose -f deploy/compose.yaml run --rm --no-deps app init
docker compose -f deploy/compose.yaml up -d
docker compose -f deploy/compose.yaml ps
curl --fail "https://$AMS_HOST/healthz"
```

The interactive console prompts for an administrator email and password and creates A01 only. The sample academic catalogue remains, so provision the correct staff, department and student accounts and review assignments before a demonstration. The HTTP setup, classroom login and sample reset routes are disabled for this deployment. The app serves only the internal network. The gateway exposes port 443 and allows TLS 1.2 and 1.3. Keep HTTP port 8080 private. Forwarded scheme and host headers are not trusted. The service expects the public hostname and matching browser Origin on POST. Cookies use Secure, HttpOnly, SameSite Strict and the host-only prefix.

Check certificate renewal before expiry. After installing a renewed chain, validate it and recreate the gateway. Confirm the public health check from a separate network. Keep the last tested image digests and configuration for rollback. The image tags in this rehearsal need pinning to reviewed digests before release. Review the [Caddy TLS configuration](https://caddyserver.com/docs/caddyfile/directives/tls) and [Waitress arguments](https://docs.pylonsproject.org/projects/waitress/en/stable/arguments.html) when changing the gateway or server.

## Backup and recovery drill

The service takes a snapshot at startup and every 12 hours while running. SQLite reserves all three databases before copying so readers can continue and writes may briefly wait. Checks include file hashes, integrity, foreign keys, row counts and table digests. A successful staging directory becomes an `ams-*` bundle. Ignore hidden partial directories. Export the verified bundles to a separate protected location and monitor capacity and copy age. A writable mount alone does not protect against loss of the host. Use `python maintenance.py plan PATH` to review retention. No automatic deletion is configured.

1. Record the incident time in UTC and the most recent good bundle from before the incident. Stop both services. Preserve the original data and any evidence.
2. Create an unused recovery location on the host. Mount its parent into an isolated app container and restore to a new child directory. Substitute the actual bundle name.
3. Reconcile the manifest, recovery report, role access, class counts, releases, pending work and sample inbox records. Use the matching application image before migrating a recovered copy.
4. Change `AMS_RECORDS` to the verified child directory, restart the stack and confirm a new backup, health check, sign-in and five-role smoke test. Record restoration time through successful service verification. Measure potential loss from the saved snapshot timestamp to the incident. Compare with four hours and 24 hours respectively.
5. If validation fails, keep the failed copy aside and select an earlier verified bundle. Escalate a missed objective immediately. Roll back by pointing the previous tested image at its matching preserved data copy.

```sh
docker compose -f deploy/compose.yaml stop
export RECOVERY_PARENT=/srv/ams/recovery
export BUNDLE=ams-REPLACE-WITH-VERIFIED-NAME
docker compose -f deploy/compose.yaml run --rm --no-deps --entrypoint python \
  -v "$RECOVERY_PARENT:/recovery" app maintenance.py restore "/backups/$BUNDLE" /recovery/verified
export AMS_RECORDS="$RECOVERY_PARENT/verified"
docker compose -f deploy/compose.yaml up -d --force-recreate
```

## Monitoring and escalation

The service reports readiness at `/healthz`. It checks the delivery thread, the supervisor heartbeat, database readability and the last successful snapshot. A backup fault makes the next readiness check fail. The supervisor retries every minute and logs event type, severity and a case reference without case text. Forward JSON stderr to the institution's approved alert system. This project does not contact an on-call service. Test routing and acknowledgement before any live use.

Run the following from an independent monitor once per minute, including when the AMS host is unavailable. Keep the monitor clock synchronised. Alert on a nonzero exit, missing probes, missing backup destination, capacity warnings, certificate expiry and missed backup intervals.

```sh
python3 supervision.py probe /var/log/ams/probes.jsonl "https://$AMS_HOST/healthz"
python3 supervision.py summary /var/log/ams/probes.jsonl /etc/ams/busy-windows.json
```

Copy `deploy/windows.example.json` and enter the approved registration and result-release windows for one month. Include an offset on each minute boundary. Only add maintenance windows with a recorded approval reference. End times are exclusive. Duplicate probes collapse into one minute with failures taking precedence. Missing minutes count against availability. Save the input windows, journal and monthly output for the 99% review.

| Trigger | Immediate owner and response |
|---|---|
| Unavailable service, failed backup, or S1 incident | Technical lead and ICT duty officer. Acknowledge within 30 minutes, contain impact and aim for recovery within four hours. |
| S2 incident | Technical lead. Acknowledge within two hours and address within one working day. |
| Missing acknowledgement or academic impact | Escalate to the ICT manager and Registrar, record the handoff time, affected period, owner and next update. |
| Recovery complete | Verify service and reconciliation, record evidence and follow-up action, then close through the support workflow. |

Protect these records and test the procedure with fictional data. The university must supply actual contacts, approve maintenance exclusions, exercise the alert route and decide on retention.
