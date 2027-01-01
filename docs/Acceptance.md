# Phase 14 acceptance record

**Release decision pending.** No institutional authorization for live data or public use has been recorded. The acceptance workbook starts with all 24 target cases and six supplementary checks pending. Automated developer checks are supporting evidence. The university owns the final decision.

## Evidence from the Windows rehearsal on 1 January 2027

| Check | Observed result | Limits |
|---|---|---|
| End-to-end workflow | 41 checks passed in `verify.py`. These included 390, 768 and 1440 px layouts, report creation, support evidence isolation, case transitions, restart, restore and rejection of a damaged backup. | Local Chromium and disposable SQLite databases. |
| Independent calculations | 32 grade boundary cases, 101 weighted results checked against Decimal arithmetic, and a half-up rounding case passed. | Sample grading policy. |
| Statement coverage | 1,826 of 2,073 executable statements in 12 Python modules, 88.08% against a 70% target. | Measured during implementation. Excludes deployment, monitoring, JavaScript, test code and third-party packages. Repeat on the release candidate. |
| 200 simultaneous synthetic sessions | 200 valid responses within three seconds. The 95th percentile was 0.948 seconds. | One synchronized loopback burst. |
| 500 simultaneous synthetic sessions | 500 valid responses within five seconds. The 95th percentile was 2.545 seconds. | One synchronized loopback burst. |
| Browser and accessibility | Chrome 159.0.8154.113 completed student registration and instructor submission by keyboard at 360 px. The scanner reported a name mismatch on the account button. The run stopped while selecting department approval. | The accessible name and test selector were revised. A successful rerun is outstanding. No final browser matrix or accessibility pass is recorded. |

The load fixture uses temporary accounts with pre-established sessions. It sends equal shares of session, academic view, support queue and transcript preview reads to Waitress on loopback. The timer starts after connection setup and includes queueing and response transfer. Checks validate the identity on each response. The figures exclude bcrypt sign-in, TLS, the reverse proxy, WAN latency, concurrent writes and sustained peak traffic. Repeat on a representative Linux staging service with realistic data, logins, mixed reads and writes, warm-up, duration and resource metrics agreed with ICT.

The measured coverage set is catalogue, directory, registry, registration, assessment, reporting, notices, operations, security, app, actors and documents. The account management workflow passed in this run after the activity-log expectation was updated to include sign-in. The full regression pass and final deployment checks remain open.

## Reproduce locally

Use a separate Python environment and normal assertions. Only approved test builds and fictional data belong in these checks.

```text
python -m pip install -r requirements-qa.txt
python -m playwright install chromium firefox webkit
python verify.py
python test_deployment.py
python test_acceptance.py chrome msedge firefox webkit --axe --output browser-evidence.json
python tools/coverage_check.py --output coverage-evidence.json
python tools/load_check.py --output load-evidence.json
python tools/acceptance.py
```

The Chrome and Edge channels require installed browsers. The test also accepts a single engine name. The first engine receives the automated accessibility scan when `--axe` is given. WebKit gives additional engine coverage. Actual Safari on Apple hardware is still required. Run the rest of the [regression suite](../README.md#repeat-verification) after changes.

## Review checklist

1. Make a dated copy of [Acceptance-cases.csv](Acceptance-cases.csv) outside the release folder. Use Pending, Pass or Fail. Supply a reviewer code and a verifiable evidence reference for each decision. Keep supporting data in the institution's restricted evidence store. Check each mapped requirement independently when several share a case.
2. Rehearse all five roles. A student registers and verifies a transcript. An assigned instructor enters scores. A department head reviews only the correct department. The Registrar approves the exact version and reconciles results. The Administrator manages accounts without academic access. Test denial paths and repeated changes as well.
3. Check each of the latest two required Chrome, Edge, Firefox and Safari releases on the approved devices. Record OS, browser version, build, role, viewport, action and outcome. Exercise at least 360 px, physical keyboards, visible focus, tab order, error announcements, zoom at 200%, light and dark contrast, and screen-reader navigation. Resizing a viewport is only a reflow check. Include a real screen reader and real browser zoom before closing I1.
4. Observe at least ten new users with consent. Give each an equivalent new fictional student and the same registration task. Record elapsed minutes, completion and assistance, including unsuccessful attempts. Collect all ten standard SUS responses in order on the 1–5 scale. Store anonymous codes only in a private copy of [Usability.csv](Usability.csv). Record Yes or No for Unaided and Completed. The calculator reports the number who registered unaided in ten minutes, sample size and mean SUS against 68. It does not infer a participant success threshold.
5. Rehearse the [backup, availability and escalation procedures](Deployment.md). Retain a complete month's evidence for the applicable operating windows and the approved exclusions. Verify the recovery objectives using an independent backup and a clean Linux host.
6. ICT and the Registrar must agree on field access, retention, escalation contacts and the security review. Check every role against the inventory below, record exceptions and obtain written approval. Record any unresolved severity 1 or 2 issue as a release blocker. The absence of a recorded issue is insufficient evidence of a completed assessment.
7. Run `python tools/acceptance.py --cases PATH --study PATH` using the reviewed copies. It checks the mappings in Requirements.csv, outstanding Must routes, Pass count, six supplementary checks, sample size and SUS scoring. Reconcile the 22 Must requirements, all Must cases, at least 23 of the 24 target cases and the six supplementary checks before requesting the release decision.

## Proposed field inventory for review

| Data | Fields and purpose | Visible to |
|---|---|---|
| Account | ID, name, email, active state, role, department, revision for identity and assignments | Account holder and Administrator. Department staff lists omit email. Classroom shortcuts expose fictional name, ID and role. |
| Authentication | Salted password hash, failed count, lock time, in-memory sessions, CSRF and expiring recovery tokens | Server. A recovery link is shown once to the issuing Administrator. The browser holds its own session cookie and CSRF token. |
| Administrative activity | Time, actor, target, action and change details, including previous and new account values | Administrator. Passwords and session tokens are excluded. |
| Student file | ID, name, programme, year, status, phone and correction history | Student's own file and Registrar. Class and review lists use names and identifiers. |
| Academic setup | Departments, programmes, terms, dates, offerings, sections, rooms, teachers, schedules, grading rules and limits | Registrar manages the setup. Role portals receive the catalogue, assignments and schedule information needed for their tasks. |
| Registration | Student, offering, plan, reservation, status, clearance, prior passes, approval and review notes | Student and Registrar. Heads review their departmental requests. Instructors receive confirmed assigned rosters. |
| Assessment | Component scores, grade, points, scale version, attempts, approval and amendment history | Assigned instructor, department reviewer and Registrar within scope. Students receive their own released results and GPA. |
| Reports | Aggregate section totals, pass rate, mean mark and term. Individual PDF transcript | Instructors by assignment, heads by department, Registrar across departments. Transcript only for the signed-in student. |
| Notifications | Event ID, account, role, department, title, message, creation and read times, local email copy | Matching recipient. Administrators can check delivery totals through the server API. |
| Support | Case, severity, reporter, updates, evidence, lifecycle and operating reviews | Reporter sees own case, original evidence and public updates. From Phase 15, Administrators manage requests and have access to historical evidence and reviews. |
| Local storage | Theme, preferences and optional offline demonstration data | Local browser profile. Shared classroom devices provide no private user boundary. |
| Operations | Health samples, timestamps, alert severity, incident ID, backup metadata and copies of all persistent fields | Restricted ICT operators. Protect snapshots and exports as carefully as the original databases. |

The deployment is still a rehearsal. No retention period or data ownership agreement is approved. Review the browser-local notes, user-entered free text, downloaded files, logs and backup retention separately before using real records.

## University decision

| Item | Status |
|---|---|
| Release identifier and evidence location | Pending |
| Registrar and academic policy approval | Pending |
| ICT assessment and data-access approval | Pending |
| Review of unresolved S1 and S2 issues | Pending |
| Authorized decision, date, owner and conditions | Pending |
