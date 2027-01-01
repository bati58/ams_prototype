# AMS improvement plan after Phase 7.1

**Current phase — 15 · Notifications and support**

Complete all subphases of one numbered phase in each implementation round. Each round should leave a working application, a way to demonstrate the change, test results and a short list of any remaining issues. Record the outcome at the end of this document before moving on.

The [Phase 7.1 addendum](Phase-7.md) describes the starting release. The [original roadmap](Roadmap.md) records earlier work. The identifiers below refer to the university targets in [Requirements.csv](Requirements.csv). Its coverage column describes Phase 2.

## Scope and working assumptions

- Keep Python, SQLite and the existing browser interface for the first improvements. Keep the current three-role demonstration usable throughout.
- Fix the existing workflows in both editions. Build new multi-user administration and official academic workflows in the authenticated Python edition first. Keep the standalone edition clearly labelled as a fictional demonstration.
- Work on disposable databases and browser profiles. Test migration and recovery on copies. Build the standalone HTML from source with `tools/build.py` and test the generated file when shared or offline code changes.
- Use fictional records. Keep provisional grade bands, credit limits and approval rules in the example screens until the academic owners confirm them.

## Phase 8 · Reliability and the data model

### 8A · Keep drafts and prevent unrelated conflicts · Complete

**Reproduce first.** Register S01 for CSE210. As I01, enter 78 and open the confirmation screen. As S02, report a support problem. Confirm the mark as I01. In 7.1 this produces HTTP 409 even though the enrolment is still at version 1. Reopening the form loses 78.

**Implementation steps**

1. Add a regression test for that sequence using separate sessions and a temporary database. Add an equivalent check for the standalone adapter.
2. In `app.py` and `web/offline.js`, distinguish a dataset reset from an individual record change. Keep reset protection for all commands, including support updates. Compare the version of the actual enrolment or case being edited. Keep the last-seat check and registration write together.
3. In `app.js` and `ams-client.js`, retain unsent marks and return reasons on a genuine conflict. Show the saved value and the draft separately. Require a new decision if the saved record changed. Clear drafts when the user signs out or the sample is reset.
4. Keep request IDs stable on retries. Verify that a retry cannot add a second event. Keep Registrar-only reset and role checks in place.

**Completion checks**

- [x] An unrelated ticket leaves the instructor able to submit 78 once. The enrolment advances to version 2 with one submission event.
- [x] Two edits to the same version cannot both succeed. The second person can inspect the unsent draft without overwriting the saved value.
- [x] An old publication decision cannot release a corrected mark. An old form cannot modify a reset dataset, even when a record ID is reused.
- [x] Two students competing for the last seat produce one registration, one conflict and one registration event in each of 25 trials.
- [x] Run the Python academic, security and integration suites, the Node client and model tests, and the affected browser workflows. Record results below.

**Verified on 1 January 2027.** The server and standalone adapter now reject a stale enrolment or support case independently. All writes carry the dataset generation. Only resetting the whole sample requires the current dataset revision. Replaying a request after an intervening write preserves its original effect.

Run `python test_conflicts.py` to exercise independent server sessions and tabs using the generated HTML. It checks a support report during mark entry, an unsent zero alongside a saved 78, a return reason retained across resubmission, and reset protection. It also interrupts the server refresh after a conflict and checks that the draft survives. Use `--html` to select a freshly built copy.

**Relevant targets** — FR-02, FR-11, FR-17, FR-19, FR-25.

### 8B · Make offline saves reliable · Complete

- [x] Update `web/offline.js` and the confirmation messages. If persistent storage fails midway, preserve the draft and offer retry. Make deliberately temporary sessions visibly distinct throughout the session.
- [x] Simulate a full browser store in the generated HTML. Verify that no durable confirmation appears on failure, then retry and reload. One saved registration and one event must remain.

### 8C · Recover a damaged standalone sample · Complete

- [x] Validate the saved academic, support and review data before use. Distinguish missing, unreadable and malformed data. Offer an export of the damaged value and an explicit Registrar reset that can run without loading it first.
- [x] Test truncated JSON and structurally invalid data through the actual standalone application. Cancelling must preserve the original. Reset must restore only the chosen sample and leave the other sample and moderator notes intact.

### 8D · Prepare for real terms and accounts · Complete

- [x] Replace the course lookup derived from S01’s view with a common catalogue. Define stable IDs for people, departments, courses, terms, sections and offerings. Link registrations to offerings. Generate the offline examples from the same fictional source.
- [x] Introduce versioned migrations, update backup validation and document the current API. Separate the form and save logic touched in Phase 8 from the large `app.js` file.
- [x] Migrate a copy of 7.1 and restore a backup. Reconcile all five views, academic events, cases and review records. Confirm a student can take the same course in a later term without duplicating an enrolment within one offering.

## Phases 9–14 · University workflows

Work down the table in order. Verify every row in the current phase before continuing.

| Checkpoint | Implementation | Demonstration required to finish | Targets |
|---|---|---|---|
| 9A · Administrator · Complete | Create, edit and deactivate accounts, assign roles, support individual sign-in and expiring password recovery. Record account changes. | Deactivate a signed-in user and confirm access ends. Reusing a recovery link fails. Account administration grants no mark-edit permission. | FR-01–04, FR-25, NFR-05, NFR-08 |
| 9B · Head of Department · Complete | Add departmental assignments and a department portal. Check access on the server for each record. | Two department heads see their own staff and offerings. Neither can open the other department’s records. | FR-02, FR-16, NFR-15 |
| 10A · Academic structure · Complete | Provide screens for departments, programmes, courses, prerequisites, credits, terms, sections, instructors and registration windows. | Set up a new term and publish an offering through the interface. The correct instructor sees it and previous results stay unchanged. | FR-08–09, NFR-13 |
| 10B · Student records · Complete | Add student profiles, programme and status changes, CSV import with row errors, and correction requests. | Import a mixed file, explain rejected rows, then review a student’s correction request and verify the change history. | FR-05–07, FR-25 |
| 11A · Timetables · Complete | Assign rooms, instructors and sessions. Create personal timetables. | Reject room and lecturer overlaps, allow adjacent sessions and display the correct personal schedules. | FR-14–15 |
| 11B · Registration rules · Complete | Enforce dates, programme eligibility, prior passes, credit limits, clashes and enabled clearance at save time. | Test each rule at its boundary. Refused requests leave seats and rosters unchanged. Repeat the last-seat trial. | FR-10–11, NFR-13 |
| 11C · Approval and add/drop · Complete | Add departmental registration decisions, pending reservations and deadline-based add/drop. | Reject a request and release its seat once. Accept a valid change before the deadline and refuse a late one. | FR-12–13 |
| 12A · Assessment · Complete | Store components, maxima, weights and scores. Calculate totals and grades using a versioned scale. | Reject invalid totals and unassigned instructors. Compare boundary grades with an independent calculation. | FR-16–18, NFR-13 |
| 12B · Result approval · Complete | Require Head of Department approval followed by Registrar approval of the same submission version before release. | Return a mark, revise it and confirm earlier approvals no longer count. Students see only their own released results. | FR-19–20 |
| 12C · Amendments and GPA · Complete | Retain old and new values, reasons, approvers and timestamps. Calculate semester and cumulative GPA under confirmed repeat rules. | Amend a published result through review, reconstruct the previous result and reconcile both GPAs across two terms. | FR-18, FR-21, FR-25 |
| 13A · Transcripts and reports · Complete | Add personal PDF transcripts, restricted dashboards and CSV/PDF enrolment and performance reports. | Reconcile totals with published records, including failed courses. Check access for each role. | FR-20, FR-23–24 |
| 13B · Notifications · Complete | Add an in-app inbox and test email delivery for decisions, deadlines and releases. | Each intended recipient gets one notice per event. Retrying a job creates no duplicate delivery. | FR-22 |
| 14A · Deployment and recovery · Verification in progress | Prepare a Linux deployment with HTTPS, scheduled backups, monitoring and operational escalation. Load lists and case histories on demand. | Restore into a clean environment within four hours with at most 24 hours of data loss. Record availability during busy periods. | NFR-03–04, NFR-06, NFR-14 |
| 14B · Acceptance · Evidence in progress | Complete load, browser, accessibility, usability, coverage, data-access and security reviews. Rehearse all five roles. | Produce the evidence below, document open issues and record the university’s release decision. | NFR-01–02, NFR-07, NFR-09–12, NFR-15 |

## Decisions needed before enforcing academic policy

| Before | Decision | Proposed owner |
|---|---|---|
| 11B–11C | Registration dates and time zone, allowable credit loads, exceptions, prior passes, clearance and approval requirements | Registrar and department heads |
| 12A–12C | Assessment weights, grade bands, rounding, repeats, approval authority and amendment rules | Registrar and examination office |
| 13A–14B | Transcript format, reporting scope, approved fields and retention | Registrar and ICT |

## Evidence for the university release

These targets come from the project report and requirements register. The local prototype tests cover a smaller scope.

- Verify all 22 Must requirements, pass all Must cases and at least 23 of 24 target cases, and complete the six supplementary checks. Resolve severity 1 and 2 issues before release.
- Measure at least 95% of requests within three seconds at 200 concurrent users and within five seconds at 500. Measure 99% monthly availability during the specified operating periods.
- Exercise core tasks from 360 px in the required Chrome, Edge, Firefox and Safari versions. Include keyboard, zoom, contrast and assistive technology checks.
- Observe at least ten new users. Measure unaided registration against ten minutes and mean System Usability Scale score against 68.
- Reconcile at least 100 independently checked results and measure business-logic statement coverage against 70%.

## Progress log

| Checkpoint | Status | Evidence and next action |
|---|---|---|
| 7.1 baseline | Reviewed | Local academic checks passed. Three additional failure cases reproduced. See 8A–8C. |
| 8A | Complete | Passed 15 academic checks, account tests, 25 last-seat trials, 41 Node tests, 12 client checks, 41 integration checks and 280 layout combinations. Chromium passed the multi-session conflicts and the server and standalone walkthroughs. |
| 8B | Complete | Quota failure preserved the original. Retry, reload and temporary-session indicators passed in Chromium. |
| 8C | Complete | Tested exact export, cancellation, isolated reset and read failure for malformed academic, case and review data. |
| 8D | Complete | Restored a populated 7.1 fixture, migrated twice, compared both samples and all five views after backup and restore. A second term accepted a repeat course once. See [API](API.md). |
| 9A | Complete | Verified creation, email login, deactivation, role changes and audit entries. Two simultaneous uses of one link produced exactly one successful password reset. Tested expiry, restart and denial of academic writes. |
| 9B | Complete | Verified H01 and H02 on separate departments. Direct queries for the other department’s instructors and offerings failed. Moving an instructor revoked the previous roster and mark access. |
| 10A | Complete | Verified academic setup, published offerings, instructor assignments and results across terms. |
| 10B | Complete | Verified CSV import, student status, correction review and record history. |
| 11A | Complete | Checked adjacent sessions, room capacity, timetable conflicts and personal schedules. |
| 11B | Complete | Checked programme, dates, prior passes, credit loads, clearance, conflicts and last-seat races. |
| 11C | Complete | Verified department decisions, seat release, deadlines, cancellation and drop followed by re-registration. |
| 12A | Complete | Verified weighted components, assignment checks, 32 boundary cases, independent calculations and scale history. |
| 12B | Complete | Verified department review, Registrar release, stale versions, concurrent reviewers and student isolation. |
| 12C | Complete | Reconstructed amendments and checked two terms with unequal credits, a failed course and three repeat rules. |
| 13A | Complete | Checked transcript isolation and reconciled scoped PDF and CSV totals with failed, pending and amended results. |
| 13B | Complete | Checked decision and release recipients, reminder dates, unread state and concurrent local mail retries. |
| 14A | In progress | Added private container configuration, backup scheduling, health and escalation checks, paged support lists and on-demand case histories. Linux and HTTPS drill pending. |
| 14B | In progress | Measured local concurrent reads and Python statement coverage. Browser retest, user study, security and institutional acceptance pending. |

### Phase 9 verification

Run `python test_actors.py` and `python test_management.py` against disposable data. The Windows launcher starts a separate, persistent classroom workspace with one student, instructor, registrar, administrator and department head. Expanding **Actor accounts** reveals a one-click sign-in button for each person. The Administrator assigns an email and password when creating an account. Registered users sign in through the form. The standalone edition now offers the same five shortcuts with simulated sign-in.

The original password-protected databases remain available through `--data-dir`. In this mode the existing Registrar controls the optional staff upgrade and one-click access is disabled. See the [setup guide](../README.md) and [API](API.md).

All five roles share the same sidebar, navigation bar, dashboard components, search, mobile controls and theme. The Administrator can filter accounts and review recent changes. Department heads can inspect instructors, course offerings and seat availability in their own department. Both editions use collapsible module groups, a pinned AMS logo and ASTU footer, and an inset navigation bar. The top-right menu opens Profile or Change password individually in the main content area. Returning from an account page restores the open form or filtered list. Theme and sidebar controls are in the navigation bar.

### Phase 10 verification

**10A and 10B completed on 1 January 2027.** The authenticated My sample workspace now supports academic setup, offering publication, student records, CSV import, correction decisions and change history. The [walkthrough](../README.md#phase-10-walkthrough) covers the new pages. The [API](API.md) describes schema version 2 and permissions.

- `python test_registry.py` verified a new term and section, hidden drafts, publication to the assigned instructor, student registration, mark publication, term switching and the earlier result. It also checked date boundaries, two sections of one course, invalid assignments and prerequisite cycles.
- The same suite imported mixed CSV rows, changed programme and status, approved a correction, rejected a stale correction and checked access restrictions, change history and restored data. Chromium checks included phone widths.
- `python test_migration.py` verified legacy copies, repeat startup and backup reconciliation. Earlier checks for seat contention and role enforcement still pass.

### Phase 11 verification

**11A, 11B and 11C completed on 1 January 2027.** See the [walkthrough](../README.md#phase-11-walkthrough) for the five-account sample and [API](API.md) for schema version 3. Run `python test_registration.py` on a machine with Chromium and Playwright.

- **11A** verified room and instructor overlap rejection, adjacent sessions, room capacity, edits, removal, personal schedules and timetable changes affecting confirmed or pending students.
- **11B** verified programme, status, dates, prior passes, clearance, minimum and maximum credits, multi-course registration and clashes at save time. Rejected requests left the roster and seats unchanged. Both direct registration and pending reservations passed 25 paired last-seat trials each.
- **11C** verified the department boundary, separate decisions on a cross-department request, rechecking eligibility, rejection and cancellation, seat release, a late refusal and stale forms after a drop. A restored pending request retained its seat. Chromium exercised Registrar, Student, Instructor and Head of Department screens at widths from 320 to 1320 pixels.
- The existing migration, account, conflict, academic, storage, integration and layout checks passed. The standalone and worked examples retain the original demonstration workflow.

Direct registration remains the default. Registrars can set rules per term and record prior passes. Addis Ababa dates, inclusive deadlines and the treatment of pending credits are provisional. Confirm the university's academic policy before operational use.

### Phase 12 verification

**12A, 12B and 12C completed on 1 January 2027.** See the [walkthrough](../README.md#phase-12-walkthrough) and [API](API.md) for the authenticated My sample workspace and schema version 4. Run `python test_assessment.py` using Chromium and Playwright.

- **12A** checked assigned-instructor access, component maxima, scores, weight totals, scale versions and retry behaviour. The independent Decimal calculation matched 101 weighted totals. The grade checks covered 32 boundary cases and rounding at an exact half.
- **12B** blocked early publication and decisions by another department. Concurrent reviewers could record one decision for a version. A return from either stage required a new submission and fresh approvals. The student saw no internal decision notes or unreleased mark.
- **12C** preserved the original release during amendment review. The suite compared earlier and revised values, reasons, dates and reviewers. It verified semester and cumulative GPA using three- and four-credit courses, a failed attempt and all three repeat rules across two terms.
- Migration and restoration preserved existing marks and a pending amendment. The Chromium walkthrough covered component configuration, a return, resubmission, two-stage publication, amendment and My GPA at 320–1320 px. The existing account, navigation, storage, integration, registration and conflict suites also passed.

The initial bands come from the existing sample. All attempts count by default. The academic owners still need to confirm the rules before operational use. The standalone My sample supports optional department review. The Worked example retains the three-role flow.

### Phase 13 verification

**13A and 13B completed on 1 January 2027.** See the [five-role walkthrough](../README.md#phase-13-walkthrough) and [API](API.md#phase-13-reports-and-notices). The authenticated My sample workspace uses schema version 5. Run `python test_reporting.py` with Chromium and Playwright against disposable data.

- Three releases of 84, 0 and 66 plus an unreleased 92 gave two passes, one failure, a mean of 50 and a pass rate of 66.67%. A pending amendment kept the zero in both the transcript and the report until publication.
- The instructor, two department scopes, Registrar, student and Administrator checks covered allowed records and refusals. Chromium exercised all five classroom accounts, export downloads, inbox read state, and layouts from 320 to 1360 pixels.
- Repeated publication, competing delivery jobs, registration denial and date boundaries were checked. Eight concurrent retries left four local emails for four notices. Reset clears test mail. Backup and restore preserve delivery state.

The transcript remains unofficial. Passes provisionally require positive grade points. The university still needs to confirm the transcript format, reporting access, permitted fields, reminder timing and retention. Email delivery uses the local test mailbox. The standalone department head can view My sample notifications and export department reports as CSV. The Worked example keeps its earlier workflow.

### Prototype scope

The five roles keep academic records, registration, assessment, department decisions, reports, administration, Help & support and Demo data. The former Evaluation, Design review, Walkthrough and Rules & checks tools are retired. The Registrar still manages registration rules and grading policy. Stale decisions are checked automatically against the submitted record version.

### Standalone account coverage

Open **AMS-Standalone.html** directly and expand **Actor accounts**. The five shortcuts include Rahel Kebede (A01) and Abel Girma (H01). The browser keeps the offline directory separate from the academic samples. Run `python test_offline_staff.py` to verify the generated file against the source and exercise all five roles in a network-disabled browser.

### Phase 14 verification

See the [deployment guide](Deployment.md), [acceptance evidence](Acceptance.md) and [review register](Acceptance-cases.csv). The private Linux deployment is separate from the classroom launcher. All tests use disposable records.

- The Phase 14 development run passed 41 workflow checks and independently reconciled 101 weighted results. Statement coverage reached 88.08% across the 12 measured Python modules.
- Local read bursts reached 0.948 seconds at the 95th percentile for 200 users and 2.545 seconds for 500. These are single-machine measurements with pre-established sessions.
- The initial Chrome accessibility run found an account button name mismatch and stopped on mobile department navigation. Both the label and test selector were changed. The full rerun and packaging are outstanding.
- Keep both checkpoints open until the deployment, restoration, monitoring and browser evidence is complete. The university must supply the observed user study, field and retention decisions, security assessment and signed release decision.

### Phase 15 · Notifications and support

| Step | Implementation | Verification |
|---|---|---|
| 15A | All roles share the notification bell, recent activity, read controls and paged Inbox. The Administrator opens the personal Inbox from the bell. Email downloads and delivery diagnostics are available only through the server API. | Check that a read action updates the preview, badge and Inbox for one recipient. |
| 15B | Sidebar counts show only actionable work. Empty queues and informational modules have no badges. | Follow mark entry, return, department approval and publication in `test_portal.py`. |
| 15C | Reporters submit a subject and message, follow replies and reopen a resolved request. Administrators manage status. Earlier histories stay available. | Test the reporter, unrelated accounts and Administrator in `test_support.py`. |
| 15D | Support opens in the main body with the same account menu, theme, sidebar, mobile drawer and draft protection. | Check keyboard navigation, mobile layout and account-page round trips. |
| 15E | Server and standalone share both views. The standalone file derives notices from its local history and saves read state per user. | Rebuild with `tools/build.py` and run the support workflow in both editions. |

The local prototype uses fictional records. Deployment approvals and the institutional review of the earlier phase remain separate.
