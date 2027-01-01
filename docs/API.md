# AMS local API

Use a loopback URL printed by the launcher. The shell sends JSON with `X-AMS-Client: portal`. A session uses an HttpOnly cookie. The client includes the session's `X-AMS-CSRF` token on authenticated POST requests. Treat the historical interface examples as model tests.

- `GET /session` returns setup status or the current actor, profile, CSRF token and remaining idle time.
- `POST /auth/setup` creates the local accounts. `/auth/login` takes an account ID or email in `id` plus a `password`. `/auth/active`, `/auth/password` and `/auth/logout` maintain or end the session.
- `POST /api` with `{"dataset":"sample","action":"view"}` returns the permitted offerings, rows and academic events. Support data uses the separate selections below. Use `example` for the worked dataset. The server derives identity from the session.
- For writes, include the view's top-level `version`, a unique `requestId` and `data.series` from the view. Retry with the identical request. A reset replaces the series and requires the latest dataset version.

| Action | Other fields inside data |
|---|---|
| register | code, offering ID (required when ambiguous) |
| submit | enrolment id, row version and whole mark from 0 to 100 or component scores as described in Phase 12 |
| return | enrolment id, row version and reason |
| publish | enrolment id and row version. My sample requires department approval on that version. |
| desk.create | All five roles. Provide title (1–120 characters) and message (1–1500 characters). New requests use severity S3. |
| desk.start and desk.resolve | Administrator only. Supply id, version and message. Start moves a reported request into analysis. Resolve closes any open request. |
| desk.report and desk.review | Earlier detailed reports and Administrator operating reviews remain available to existing integrations. |
| desk.comment, desk.assign, desk.cause, desk.correct, desk.verify, desk.close, desk.reopen | Case id, case version, public message and any required evidence. Reporters can comment on or reopen their own requests. Other transitions require an Administrator. |
| reset | No further fields. Registrar only. |

A successful academic write returns a fresh scoped view. HTTP 400 indicates invalid fields, 401 an expired or missing login, 403 a denied action, 409 a stale or conflicting decision and 503 unavailable storage. Re-read a conflict and obtain a fresh decision before writing.

## Local sign-in

The default launcher uses the classroom database at `actor-data` or the directory supplied with `--actors-dir`. The first launch provisions five fictional accounts. `GET /session` includes an `actors` array of IDs, names and roles. `POST /auth/actor` takes one of the five starter IDs in `id`. The server uses the corresponding email and internal password to authenticate, checking the account role, status and lock. Successful requests create a standard session. Newly registered accounts use `/auth/login`.

Anyone who can reach the classroom service can use all five roles. The classroom account database has a workspace marker and an installation-specific seed. The launcher refuses to use an existing private account database for one-click access. Explicit `--data-dir` starts password-protected mode and disables `/auth/actor`.

## Accounts and departments

The Python service enforces the current account role, status and revision on authenticated requests. In password-protected mode, when setup returns `upgrade: true` on `GET /session`, supply the existing R01 password as `current` and the new three-account starting password as `password` to `POST /auth/setup`. An empty private directory requires a starting password for eight sample accounts. Each has its own salted hash.

| POST endpoint | Action | Input and effect |
|---|---|---|
| `/admin` | view | Administrator only. Returns accounts without credentials, available roles, departments and the latest 100 account events. |
| `/admin` | create | Supply id, name, role, unique email, initial password and a department for students, instructors or heads. The server stores a salted bcrypt hash and returns the directory. The account is ready for email sign-in. |
| `/admin` | edit | Supply the profile fields, current revision and a Boolean active flag. Password changes and resets have separate routes. The id stays fixed. Any change revokes the target's sessions and unused links. |
| `/admin` | recovery | Supply an active id and current revision. Returns a replacement resetToken and expiresIn in seconds. |
| `/auth/recover` | No action field | Supply token and password. A successful change ends the account's sessions and revokes all outstanding links. |
| `/department` | view | Head of Department only. Returns the assigned department, instructor list and active-term offerings in the shared sample, with enrolled and pending counts, requests and sample series. |
| `/department` | decide | Review a pending request in the assigned department. See Phase 11 below. |
| `/department` | result | Approve or return a result for the assigned department. See Phase 12 below. |
| `/department` | staff or offering | Supply id. The server limits the lookup to the signed-in head's department. A missing or inaccessible record returns 403. |

Links carry their token in the URL fragment. The server holds them in memory for up to 900 seconds. The account database stores the change history separately from academic events. Its version 1 migration preserves the five existing password hashes and adds profile fields, role, department, status, revision and the account event table. Account history survives academic resets and database backups.

The academic API accepts Student, Instructor and Registrar accounts. Its `people` map contains names and roles for the current view. Only active instructors in the offering's department have access to their assigned rosters. An offering without a current instructor returns a null instructor.

## Academic schema

Version 1 uses immutable person IDs, departments, courses, terms, sections, offerings and prior passes. Each enrolment references an offering and is unique within that offering for its student. A single term is active. The original course codes remain the first three offering IDs to retain old references. Changing the active term leaves the previous rows and history in place.

Before upgrading an existing installation, stop the old service, keep the original data and start with a copy. Startup migrates version 0 automatically. Run `python test_migration.py` to rehearse both old and current backup formats on disposable data.

## Phase 10 academic records

Schema version 2 adds programme and credit information, term dates, draft offerings, student profiles, correction decisions, import receipts and change history. Start with a backup copy when upgrading a Phase 9 workspace. Migration preserves the existing offering IDs, terms, enrolments and event rows. Both versions 1 and 2 remain restorable.

The Python edition returns a role-specific `registry` in the `sample` view for students and registrars. The student response contains only that student's academic details, correction requests, released results and reference choices. Registrar responses include all records and a separate `registry.version`. Pass that number as `data.revision` on Registrar registry writes, alongside the normal series and request ID. A stale edit returns 409.

| Action | Fields in data |
|---|---|
| registry.department | id, name, edit |
| registry.programme | id, name, department, edit |
| registry.course | id, name, programme, credits, optional prerequisite, edit |
| registry.term | id, name, year, start, end, opens, closes, edit. Use ISO dates. |
| registry.activate | id of the term to make current |
| registry.section | id, name, term, edit |
| registry.offering | id, code, section, instructor, capacity, published, edit |
| registry.student | id, name, programme, year, status, phone, edit |
| registry.import | csv as UTF-8 text up to 48,000 bytes. Returns accepted count and row errors in registry.imported. |
| registry.request | Student only. Supply field, proposed and reason. The account determines the student. |
| registry.review | Registrar only. Supply id, decision (Approved or Rejected) and response. |

Use Boolean `edit` and `published`. Registration checks the active term and published offering, dates, qualification, availability and other sections of the same course in one write transaction. A term switch preserves previous enrolments. Academic sample reset clears registrations, marks and sample operations, activates T1 and retains setup, student records, corrections and their history.

## Phase 11 timetables and registration

Academic schema version 3 adds rooms, weekly sessions, term rules, term clearance, registration requests, per-department decisions and withdrawn enrolments. Startup migrates earlier versions. Back up the source folder first. Use `python test_registration.py` to exercise the version 2 migration, an approval across two departments and recovery of a pending reservation.

In the authenticated `sample` view, `schedule.sessions` contains the Registrar's full active-term timetable, an instructor's assigned published sessions or a student's confirmed classes. Students also see published session choices in `schedule.classes`, their own `plans`, `standing`, `confirmed` and `reserved` credits, the term `policy` and local `today`. Registrars see rooms, standing by student and all requests. Each plan item has a request ID, course, section, overall status and any department decision, reviewer, time and note. The same request ID can occur for several sections. The Registrar's offering counts distinguish `enrolled` from `reserved`. Available seats exclude both.

Use the normal `POST /api` envelope with `dataset` set to `sample`. Include the active term ID in `data.term` on all actions below. Registrar writes also require `data.revision` from `registry.version`.

| Action | Role | Additional fields in data |
|---|---|---|
| registry.room | Registrar | id, name, capacity, edit. Rooms are shared across terms. |
| registry.lesson | Registrar | offering, room, day (Monday 1 through Sunday 7), start and end in 24-hour HH:MM. Include the numeric session id for an edit. |
| registry.removeLesson | Registrar | session id and offering |
| registry.policy | Registrar | minimum, maximum (nullable), restrict_programme, clearance, approval and deadline (ISO date or null). Flags are Booleans. |
| registry.clearance | Registrar | student, cleared (Boolean) |
| registry.priorPass | Registrar | student, course, passed (Boolean). Applies across terms. |
| registry.add | Student | offerings as a non-empty array of offering IDs. The server accepts or refuses the whole set. |
| registry.cancelPlan | Student | id of the student's own pending request |
| registry.drop | Student | offering and integer version from the row's dropVersion, available for unassessed registrations with a configured deadline |

`register` uses the same save checks for a single course. Registration requires an active student record, an open window, a published offering, available capacity, no prior registration or reservation for the course in that term, recorded prerequisites, no timetable conflict and compliance with term rules. The server checks and writes inside one SQLite transaction. See the [walkthrough](../README.md#phase-11-walkthrough) for date and credit boundaries.

For a signed-in Head of Department, `POST /department` with `action: view` includes `series` and `requests` scoped to that department and term. Send the following fields at the top level to decide a request.

```json
{"action":"decide","series":"current sample series","id":1,"decision":"Approved","reason":"Section reviewed."}
```

A decision must be `Approved` or `Rejected` with a non-empty note. Only the first decision per department on a pending request is accepted. The final approval rechecks current eligibility and moves all seats to class lists together. A rejection or cancellation releases all seats once. Repeated or stale decisions cannot change the outcome. A dropped enrolment leaves the active roster. Re-enrolling increments its version, protecting the new row from older mark and drop forms.

Reset clears all term requests, reservations, decisions, withdrawals and enrolments. It retains rooms, sessions, rules, clearance and prior passes along with academic setup. Backup validation includes all new tables.

## Phase 12 assessment and publication

Schema version 4 adds grading policies, per-offering assessment plans, immutable submissions and version-specific decisions. Back up the data folder before starting the new server. Migrating a version 3 database preserves enrolments and events. A surviving historical mark is recorded as a single imported score using scale 1. Existing releases stay released, with the original publication actor and time. Pending submissions need department approval. Unrecorded historical scores and approvals are unavailable.

Use the authenticated `sample` workspace. All `POST /api` writes keep the usual top-level version, request ID and `data.series`. The row or policy version below is a different number inside `data`.

| Action | Actor | Fields in data |
|---|---|---|
| components | Assigned instructor | offering, revision from the offering's plan, components as an ordered array of objects with name, maximum and weight. Revision starts at 0. |
| grading | Registrar | version from assessment.policy, bands as descending arrays of minimum, grade label and points, and repeats as all, latest or best |
| submit | Assigned instructor | id, enrolment version, ordered scores, plan revision and scale version. An unconfigured offering also accepts a single integer mark from 0 through 100. |
| amend | Assigned instructor | Same fields as submit plus a required reason. Start from a published row. Use the original release's scale. Resubmit returned amendments with submit and a reason. |
| return | Registrar | id, current version and reason. The instructor can revise the submission. |
| publish | Registrar | id and current version. This records final approval and releases the result atomically. |

Example component configuration inside `data` follows.

```json
{
  "series": "current sample series",
  "offering": "CSE210",
  "revision": 0,
  "components": [
    {"name": "Coursework", "maximum": 40, "weight": 40},
    {"name": "Final exam", "maximum": 100, "weight": 60}
  ]
}
```

Component names must be unique. The server accepts 1 to 12 entries, positive maxima up to 9999, positive weights summing to 100 and non-negative scores through each maximum. Component values accept up to two decimal places. The plan locks when any student in the section has a submission. Each scale has 2 to 20 unique bands with non-increasing points from 0 through 10. The last minimum must be zero. The [walkthrough](../README.md#phase-12-walkthrough) describes rounding, repeats and amendments.

For a Head of Department, `POST /department` with `action: view` returns `results` for that department's active-term submissions. Submit the following at the top level. The decision can be `Approved` or `Returned` and requires a note.

```json
{"action":"result","id":"S01-CSE210","version":2,"series":"current sample series","decision":"Approved","reason":"Scores checked against the exam record."}
```

Department approval leaves the submission version unchanged. It records a unique decision against that version. A return changes the row version. A resubmission creates a new snapshot and restarts review. A different Registrar must approve the exact submission the department approved. Repeated decisions, stale versions and early publication fail with 409. Read the queue again after an interrupted decision.

Instructor and Registrar rows include `submissions` with saved components, total, grade, points, version, scale, actor, time, amendment reason and reviewer decisions. `departmentApproved` indicates readiness for final approval. Student rows and `registry.results` use only that student's most recent release per enrolment. The prior release stays visible during an amendment. Students receive `assessment.gpa` and Registrars receive `assessment.gpas` by student. Both include semester totals, cumulative quality points, counted credits, GPA and included enrolment IDs. Only the Registrar receives the full grading policy history.

Reset clears score submissions, decisions and amendment history with the enrolments. It keeps grading versions and assessment plans. The backup includes all four new tables. Use `python test_assessment.py` to rehearse the migration, review, GPA and recovery flows.

## Phase 13 reports and notices

Schema version 5 adds `notice` and `test_mail` to both academic databases. Only the authenticated **My sample** workspace emits messages and exposes these routes. Existing records are preserved on upgrade. Historical decisions are not replayed. Stop the service and back up the original folder before upgrading. Reset clears notices and their email copies. Backup and restore include both tables.

Send JSON by POST with the session cookie, `X-AMS-Client: portal` and the current `X-AMS-CSRF` header. Both routes use the authenticated identity. Omit `dataset` or use `sample`. Changing the actor or sending the Worked example dataset fails with 403. Downloads are attachments with caching disabled.

### POST /reports

| Body | Access and response |
|---|---|
| `{"kind":"transcript","format":"pdf"}` | Student only. Own all-term transcript with the latest release per enrolment, term GPAs and cumulative GPA. |
| `{"kind":"enrolment","term":"T1","format":"csv"}` | Staff totals for published sections. Includes capacity, enrolled, reserved and available seats. |
| `{"kind":"performance","term":"T1","format":"view"}` | Staff summary and section rows for enrolments, releases, unreleased registrations, passes, failures, mean mark and pass rate. |

`format` defaults to `view` for a JSON preview. Staff reports accept `view`, `csv` and `pdf` and default to the active term. A transcript accepts `view` or `pdf` only. Instructors see their assigned sections in their current department. Department heads see their own department. The Registrar sees all departments. Administrators have no academic report access. Staff exports contain section aggregates and no student identifiers.

Each request reads one database snapshot. Withdrawn registrations and pending reservations do not contribute to grade statistics. The latest Registrar-approved version supplies the stored mark and grade points. Positive grade points count as a pass. The denominator for pass rate and mean mark is the number of releases, including failures. An empty denominator yields JSON null. CSV uses UTF-8 with a byte order mark and prefixes formula-like text with an apostrophe.

### POST /inbox

| Body | Effect |
|---|---|
| `{"action":"count"}` | Personal unread count for the bell. This read skips email and deadline processing. |
| `{"action":"view","personal":true,"limit":5}` | Recent notices for any of the five roles. Administrators include `personal:true` for personal view, read, readAll and email actions. |
| `{"action":"view"}` | Academic roles get one page of their own notices, newest first, and `unread`. The Administrator gets only `total`, `pending`, `delivered` and `latest`. |
| `{"action":"read","id":7}` | Record the first read timestamp and return the updated inbox. |
| `{"action":"readAll","through":7}` | Mark the signed-in user's visible notices through this ID as read. Later arrivals remain unread. |
| `{"action":"email","id":7}` | Download a recipient-owned RFC email as `message/rfc822`. |
| `{"action":"retry"}` | Administrator only. Check deadlines, retry queued test mail and return delivery totals. |

Academic sample and department snapshots include an unread count. The inbox checks the account ID and role, plus the current department for instructors and department heads. A review, decision or release creates its notices in the same transaction as the change. A unique event and recipient pair prevents repeats. Registration requests go to the relevant department heads, correction requests to Registrars and decisions to the affected student. Result submissions go to department heads, approved submissions to Registrars, returns to the assigned instructor and releases to the student and instructor. Messages omit grades and review notes.

The local worker checks each minute. Opening the inbox or retrying also runs a check. Active students receive reminders once per active term, deadline type and due date in the inclusive three-day lead window through the due date in Addis Ababa. The local email sink stores one MIME message per notice. It uses the account email or a fictional address under `ams.example`. A saved copy is the delivery receipt. Inactive or reassigned recipients with a mismatched scope are skipped. Nothing is sent over SMTP. No production retention period is configured.

Run `python test_reporting.py` to verify permissions, report reconciliation, deadline boundaries, retry behaviour, browser downloads and recovery.

## Support and data loading

Ordinary academic snapshots omit cases, timelines, operations reviews and the database integrity scan. To load support records, POST an authenticated view request to `/api` with `dataset` and a `desk` selection. Keep the returned `series` on later requests. The service rejects a stale series with 409. The server checks the actual session and limits all case selections to the reporter or Administrator. All five roles may use support. The server still requires an academic role for academic views and actions.

In My sample, opening or updating a request sends an in-app notice to the other party. The reference and status are included. The subject, original description and staff reply stay in the support record. The portal maps `Reported` to Open, `Closed` to Resolved and other stages to In progress.

| desk value | Returned records |
|---|---|
| `{"page":"queue","query":"seat","status":"Reported","offset":0,"limit":10}` | Case summaries without histories. The filtered total controls paging. Counts of open, urgent and closed cases cover the entire authorized queue. |
| `{"page":"case","id":1}` | One authorized case with its ordered timeline. A reporter sees supporting details for the original report only. |
| `{"page":"reviews","offset":0,"limit":10}` | Administrator-only review history, periods and integrity status. |
| `{"page":"export"}` | Explicit complete export of the caller's permitted histories. Includes reviews for the Administrator. |

Queue, reviews and inbox selections use a zero-based integer `offset` and a `limit` of 1–50, default 10. Inbox responses include `total` and `newest`. Use `newest` as the through-ID when marking all pages read. Newer arrivals retain their unread state.

A support write returns the affected case or the review page. Replaying an accepted report returns the same case even if newer reports exist. The additive `case_receipt` table links new requests to their cases and is included in backup reconciliation when present. Existing Phase 13 schema version 5 databases receive the new table and queue indexes on startup.

The [private gateway](Deployment.md) requires the configured HTTPS host, matching Origin for POST and a secure session cookie. Classroom shortcuts, web initialization and sample resets are disabled. `GET /healthz` returns only `{"ready":true}` with 200 or `{"ready":false}` with 503. The classroom launcher continues to use loopback HTTP.
