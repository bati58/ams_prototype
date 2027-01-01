# AMS Phase 2 · Requirements and business rules

**Group 1 · Adama Science and Technology University · SEng4303**  
**Day 5 System Requirements Review** · Candidate specification for discussion. Academic approval and live service verification are still open.

This release extends the three-role Phase 1 browser project. Students can see why a course is blocked. Instructors can identify a correction and verify a mark before submitting it. The Registrar can see which version is current and why an earlier decision cannot be used.

## How to review the build

Open **Rules & checks** from the sidebar. **Current records** uses the selected identity and the same records as the dashboard. Its action buttons open the real sample forms. **Policy example** lets reviewers change hypothetical conditions. Examples never reserve a seat, issue a result, save grades or approve a submission.

| Review as | Try this | Expected outcome |
|---|---|---|
| S01, then S02 | Open CSE310 under Current records. | S01 needs a previous pass in CSE210. S02 already has it. Taking CSE210 this term cannot meet the prerequisite. |
| Student | Under Policy example, set term credits to 25 and timetable to Overlap. | Two rules block selection. Change to 24 credits and No clash. With the other defaults, the selection becomes eligible. |
| I01 | In the worked example select the returned CSE220 record. | The previous mark and the specific correction appear beside the action. I02 has a separate roster. |
| Instructor | Try the weighted example, then change the exam weight from 70 to 60. | The initial total is 65.9%, B− and 2.75 points. A 90% weight total blocks the calculation. |
| R01 | In the worked example choose CSE210. Test the outdated v2 decision. | The record stays at v4. Reload it to review 82. No new event is recorded for the refused attempt. |
| Registrar | In Policy example, switch the review copy from v2 to v4, then change the department decision to Pending. | Current approvals permit publication in the example. Removing the department decision clears Registrar approval and blocks release. |

## Scope and interpretation

- **Sample** means the one-term classroom workflow from report §§3.5–3.6. The build runs the checks in JavaScript against fictional browser data. A demo identity selects a view. There are no credentials or server-enforced permissions.
- **Example** means an isolated calculator for the proposed rules in Tables 14–15. The values are illustrative. An example decision has no effect on any course or personal record.
- **Deferred** means a target capability still needs implementation. **Partial** means the sample demonstrates only the stated subset. Neither designation closes a university requirement.
- **N**, **FR**, **NFR** and **BR** identify needs, functional requirements, quality requirements and business rules from the report. **P** identifies a check for the report’s sample. **TC**, **D**, **I** and **A** identify planned target tests, demonstrations, inspections and analyses. A match to a check is a verification route, never proof of a pass.

The report assigns 22 Must, 15 Should and 3 Could priorities across 40 target requirements. All 13 stakeholder needs have a verification route below. The remaining stakeholder decisions appear at the end.

## Actions, exceptions and ownership

Accountability below is proposed for review. A role identifies who validates the rule. The developer implements it and the test engineer repeats the associated checks. All actions must recheck the saved state when confirmed. Cancellation changes nothing. A rejected write must leave the previous state, version, seat count and event list intact.

| Owner and screen | Required outcome | Refusal or recovery | Need and requirement | Evidence route |
|---|---|---|---|---|
| Student · Dashboard and Courses | Display the three offerings, remaining seats and own status. Opening a row explains the decision. | Explain a missing prior pass separately from a full course. Show alternatives. | N-01 · FR-10/11 | P-01/04 |
| Student · Confirm registration | Recheck eligibility. Save one student–offering pair, one event and one occupied place. The assigned roster reflects the change. | Reject duplicates, another claim on the last place or an unmet prerequisite. Show the latest availability. | N-01 · FR-10/11 | P-02–05 |
| Student · My registrations and My results | Display the student’s own confirmed places. Until publication use Awaiting publication. Show a released mark including zero to the enrolled student. | Never expose staff comments, unpublished marks or another student’s results in the student data view. | N-02/07 · FR-02/20 | P-08/11 |
| Instructor · My classes and Class lists | I01 sees CSE210 and CSE220. I02 sees CSE310. List registered students from the same records. | An unrelated offering must be absent. Refuse a submission from an unassigned actor. | N-03/07 · FR-02/16 | P-02/07 |
| Instructor · Mark entry and Submitted | Validate a whole number from 0 through 100. Confirm the person, class and value. Freeze edits when submitted. | Reject blank, decimal, negative or excessive values. Correct input before committing. | N-03 · FR-17 | P-06–08 |
| Instructor · Returned | Show the current mark, version and Registrar feedback. Resubmitting advances the version and sends the corrected mark for fresh review. | Refuse superseded edits or attempts on a published mark. Reopen the latest record. | N-03/11 · FR-17/21 | P-09/10/12 |
| Registrar · Review queue and Returned | Review one submitted version. Return it with a reason, which the assigned instructor sees. The sample allows 1–300 characters after trimming. | Reject blank feedback. A returned item cannot be published until resubmitted. | N-05/11 · FR-19/25 | P-08–10 |
| Registrar · Publish and Published | Confirm the current submitted version, lock the result, record one event and reveal the mark to its owner. | Reject a stale review and offer a reload. Reject direct edits and duplicate publication. | N-02/05/11 · FR-19/20/21 | P-10–12 |
| Registrar · Event history | Show accepted changes with sequence, student–offering ID, actor, state, UTC time, version and any return reason. | Rejected attempts add no event to this academic history. The sample cannot reconstruct prior numeric marks from event history. | N-11 · FR-25 | P-10/12/13 |
| ICT · Storage and recovery | Retain the record and event together. Reopen pending and published records. Recover matching student and Registrar views. | Surface failed saves. Rollback, database reopen and restore need the Python/SQLite build. | N-11/13 · FR-25, NFR-04 | P-13–15 |
| Design lead · Every portal | Scope cards and charts to the selected actor. Provide keyboard controls and a 360 px layout. Switching identities closes the prior form and resets the example. | Verify navigation, focus and labels. If storage is unavailable at startup, disclose the temporary session. | N-07/10/12 · FR-02/24, NFR-09–11 | TC-18/23, I1 |
| Requirements analyst · Rules & checks | Explain current decisions from the same records and offer independent proposed-policy examples. | Switching or resetting an example must leave both saved datasets unchanged. | N-01/03/04/05/07 · BR-01–08 | Interface isolation tests and TC-07–09/13–16 examples |

## One enrolment through the sample

Start with **My sample** after a fresh reset. Only S02 has a historical CSE210 pass. CSE210 has one seat with I01, CSE220 has three with I01 and CSE310 has two with I02.

| Decision on S01 · CSE210 | Resulting state | What S01 sees | Accepted events |
|---|---|---|---|
| S01 registers | Registered v1 | Seat confirmed | 1 |
| I01 submits 78 | Submitted v2 | Awaiting publication | 2 |
| R01 returns “Please check the laboratory total.” | Returned v3 | Awaiting publication | 3 |
| I01 submits 82 | Submitted v4 | Awaiting publication | 4 |
| R01 attempts to publish v2 | Conflict, unchanged v4 | Awaiting publication | 4 |
| R01 reloads v4 and confirms publication | Published v5 | 82 / 100 | 5 |

The **Worked example** contains other enrolments. Its global history already includes other events. Compare the five events for this record only. P-12 uses a separate direct path of registration, submission and publication with exactly three events.

## Eight business rules

| ID and links | Three-role sample | Proposed policy and unresolved scope |
|---|---|---|
| BR-01 · FR-09/10 | One fixed sample term is available. | The example tests open and closed conditions. Configured dates, time zone and permitted-date message still need real term management. |
| BR-02 · FR-11 | Use the recorded prior pass, never a current registration. | Example requires at least D. Confirm equivalencies, repeat treatment and all prerequisite courses. |
| BR-03 · FR-11, NFR-13 | Single-course confirmation has no whole-term minimum. | Example accepts 12–24 credits inclusive. Real load calculation needs course credits, all term selections and approved exceptions. |
| BR-04 · FR-11 | Occupancy determines remaining seats. Recheck on confirmation. | Example also blocks timetable overlaps and missing enabled clearance. Date/time comparisons and clearance sources are deferred. |
| BR-05 · FR-17/18 | Accept one integer 0–100. Zero is a valid mark. | Example checks each score against its maximum and requires 100% total weight. The sample stores no letter grade or GPA. |
| BR-06 · FR-02/17 | Only the assigned instructor can submit an initial mark or revise a returned one. | The example distinguishes draft, submitted, returned and published work. A saved draft service is deferred. |
| BR-07 · FR-19 | Current submission goes directly to R01. Returning it requires a new submission and review. | Example requires submission, current department approval, current Registrar approval and then publication. A separate HOD account is deferred. |
| BR-08 · FR-21/25 | Publication locks the record. Return feedback applies before publication only. | The example explains the lock. A formal amendment needs authority, reason, retained original values and a recorded revision. It is deferred. |

The Instructor example uses scores of 24/30, 21/30 and 62/100 with weights of 15%, 15% and 70%. Contributions are 12, 10.5 and 43.4. The total of 65.9 gives B− and 2.75 points. It uses the highest lower bound reached before display rounding. For this calculator, scores accept one decimal place and weights use whole percentages. These are demonstration input choices.

| Minimum percentage | 90 | 85 | 80 | 75 | 70 | 65 | 60 | 50 | 45 | 40 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Grade | A+ | A | A− | B+ | B | B− | C+ | C | C− | D | F |
| Points | 4.00 | 4.00 | 3.75 | 3.50 | 3.00 | 2.75 | 2.50 | 2.00 | 1.75 | 1.00 | 0.00 |

TC-14 checks 39.9, 40.0, 69.9, 70.0, 89.9 and 90.0 against F, D, B−, B, A and A+. For later TC-15, grades A, B, C on 3, 4, 3 credits yield 3.00. Adding 10 eligible previous credits at 2.00 yields 2.50 cumulative. The university must confirm which repeats count before adopting a calculation.

## Traceability for the university system

The register follows the report’s Tables 4–9. Need numbers refer to N-01 through N-13. Numeric check IDs refer to TC-01 through TC-24. The six supplemental references match report §4.3. Each row states what a reviewer must observe in the target service. **Partial** and **Example** flag limited evidence only. **Deferred** leaves the target work open.

| Need | Outcome | Proposed reviewer |
|---|---|---|
| N-01 | Timely registration with a clear refusal reason | Students |
| N-02 | Private access to personal details, timetable, released results and transcripts | Students |
| N-03 | Correct roster and assigned mark entry | Instructors |
| N-04 | Consistent grades and GPA | Instructors and Registrar |
| N-05 | Departmental review of registrations, results and reports | Department heads and deans |
| N-06 | Consistent academic records | Registrar |
| N-07 | Restricted data and actions | Registrar, ICT and management |
| N-08 | Controlled accounts, roles, courses and terms | Administrator and Registrar |
| N-09 | Decisions, deadlines and release notices | Students and instructors |
| N-10 | Reconciled enrolment and performance figures | Management and deans |
| N-11 | Recovery, maintenance and traceable changes | ICT |
| N-12 | Accessible, understandable phone and desktop tasks | All users |
| N-13 | Reliable use during peak periods | Users and ICT |

### Functional requirements

| ID | Priority | Need | Target outcome | Check | Phase 2 coverage |
|---|---|---|---|---|---|
| FR-01 | Must | 07 | Active users authenticate with username or email and password. | 01, 02 | Deferred · demo selector only |
| FR-02 | Must | 07 | Enforce role and record access on every operation. | 03 | Partial · selected views and write guards |
| FR-03 | Must | 08 | Admin creates, changes and deactivates accounts and assigns roles. | 04 | Deferred |
| FR-04 | Should | 07 | Single-use reset links expire as configured. | 04 | Deferred |
| FR-05 | Must | 06 | Registrar maintains student details, programme, year and status. | 05 | Deferred |
| FR-06 | Should | 06 | Import valid CSV rows and explain rejected row numbers. | 05 | Deferred |
| FR-07 | Could | 02 | Students view their details and request corrections. | D1 | Deferred |
| FR-08 | Must | 06, 08 | Authorised staff maintain programmes, course codes, credits and prerequisites. | 06 | Deferred · fixed sample catalogue |
| FR-09 | Must | 08 | Registrar defines academic years, terms and windows. | 06, 07 | Example · open or closed only |
| FR-10 | Must | 01 | Accept eligible current programme offerings in the permitted period. | 07 | Partial · fixed term and offerings |
| FR-11 | Must | 01 | Reject failed prerequisites, loads, clashes, capacity and enabled clearance checks. | 08, 09 | Partial · prior pass, duplicate and capacity. Other conditions are examples. |
| FR-12 | Should | 05, 09 | Record and communicate an HOD registration decision. | 10 | Deferred |
| FR-13 | Should | 01 | Allow valid add and drop changes only by the deadline. | 11 | Deferred |
| FR-14 | Should | 02, 08 | Reject room and lecturer scheduling conflicts. | 12 | Deferred |
| FR-15 | Should | 02 | Give students and instructors their personal timetables. | 12 | Deferred |
| FR-16 | Must | 03 | Show only assigned rosters. | 13 | Partial · selected instructor view |
| FR-17 | Must | 03 | Accept valid component and exam marks from the assigned instructor. | 13 | Partial · one mark. Components are examples. |
| FR-18 | Must | 04 | Calculate totals, grade, semester GPA and cumulative GPA under the applicable scale. | 14, 15 | Example · total, grade and points only |
| FR-19 | Must | 05 | Require HOD then Registrar approval of the current version before publication. | 16 | Partial · Registrar and version checks. HOD sequence is an example. |
| FR-20 | Must | 02 | Let students see their released results and download a personal PDF transcript. | 17 | Partial · published result view only |
| FR-21 | Should | 11 | Lock published results and retain authorised correction reasons. | 16, 19 | Partial · lock only after release |
| FR-22 | Should | 09 | Deliver in-app and email notices for decisions, deadlines and publication. | 10 | Deferred · local confirmations only |
| FR-23 | Should | 05, 10 | Export enrolment, performance and pass rates to PDF and CSV. | 18 | Deferred |
| FR-24 | Could | 10 | Restrict dashboard totals to the signed-in user’s reporting scope. | 18 | Partial · counts for the selected identity |
| FR-25 | Must | 11 | Record actor, time, action and affected record for security and data changes. | 19 | Partial · accepted academic transitions only |

Report §3.4.3 allocates FR-01–04 to M1 identity, FR-05–07 to M2 student records, FR-08–09 to M3 academic structure, FR-10–13 to M4 registration, FR-14–15 to M5 timetables, FR-16–21 to M6 assessment, FR-22 to M7 notices and FR-23–24 to M8 reporting. FR-25 and all quality requirements cut across these modules.

### Quality requirements

| ID | Priority | Need | Measurable target | Check | Phase 2 coverage |
|---|---|---|---|---|---|
| NFR-01 | Must | 12, 13 | At least 95% of requests complete in 3 seconds at 200 concurrent users. | 20 | Deferred |
| NFR-02 | Should | 13 | At least 95% complete in 5 seconds at 500 concurrent users. | 20 | Deferred |
| NFR-03 | Should | 13 | Monthly availability of 99% or better during registration and release, excluding approved maintenance. | A1 | Deferred |
| NFR-04 | Must | 11 | Daily backups, restore in at most 4 hours, at most 24 hours of data loss. | 22 | Deferred |
| NFR-05 | Must | 07, 11 | Only individually salted bcrypt or Argon2 password hashes. | 21 | Deferred |
| NFR-06 | Must | 07 | Deployed browser traffic uses TLS 1.2 or newer. | 21 | Deferred |
| NFR-07 | Must | 07, 11 | No unresolved severity 1 or 2 findings at the agreed assessment. | 21 | Deferred |
| NFR-08 | Should | 07 | Expire after 30 idle minutes. Lock accounts for 15 minutes after five consecutive failed sign-ins. | 02 | Deferred |
| NFR-09 | Should | 01, 12 | Unaided registration within 10 minutes and mean System Usability Scale score at least 68. | 23 | Deferred · observe at least ten new users |
| NFR-10 | Must | 12 | Core tasks from 360 px in the latest two Chrome, Firefox, Edge and Safari versions. | 23 | Partial · Chromium viewports only |
| NFR-11 | Could | 12 | Readable contrast, labelled controls and keyboard access to all core tasks. | I1 | Partial · automated checks on selected views |
| NFR-12 | Should | 11 | Document interfaces and measure at least 70% statement coverage in business logic tests. | A2 | Partial · model contract and tests, coverage target unverified |
| NFR-13 | Must | 04, 08 | Authorised changes to scales, credit limits and windows require no code edits and preserve prior results. | 24 | Deferred · hypothetical inputs only |
| NFR-14 | Should | 11 | Run an open-source stack in Linux containers. | D2 | Deferred |
| NFR-15 | Must | 07, 11 | Restrict collection and access to an approved inventory of fields and roles. | I2 | Deferred · inventory needs approval |

D1 covers profile correction, D2 clean deployment, I1 accessibility, I2 inventory and access, A1 measured availability and A2 interface documentation and test coverage. Full acceptance depends on independent evidence for each applicable check.

## Verification record

**Build** · AMS Phase 2, local browser prototype. Automated checks in headless Chromium 156 on Linux and Node.js 24.22.3 used fictional data. The 360 and 1440 px results are viewport checks. The supplied browser scripts create isolated contexts, separate from your own sample. No users have signed off on the proposed requirements.

| Report test | Observed in Phase 2 | Evidence boundary |
|---|---|---|
| P-01 | Three offerings, capacities 1, 3 and 2 and correct prior pass. | Model |
| P-02 | S01 took CSE210. I01 saw the enrolment and the seat count became zero. | Model and browser |
| P-03 | Duplicate registration left occupancy and events unchanged. | Model |
| P-04 | S01 was blocked from CSE310. S02 was eligible and registered in the model. | Model and browser |
| P-05 | Two tabs submitted for the last seat. One succeeded, one reported a conflict, one event remained. | Same Chromium profile and origin with Web Locks. Multi-client transaction check pending. |
| P-06 | 0 and 100 were accepted. Blank, decimal, negative and excessive values were refused. | Model and form |
| P-07 | Wrong roles and unrelated instructors could not perform the operation in the model. | No authentication or protected endpoint |
| P-08 | R01 saw 78 while the projected student view withheld it. | Model and browser |
| P-09 | Blank feedback was refused. The corrected submission was 82. | Model and browser |
| P-10 | An earlier v2 confirmation was refused after v4 existed. | Model and two browser tabs |
| P-11 | The published mark appeared for S01 and was absent from S02’s view. | Model and browser |
| P-12 | Direct overwrites failed in the independent three-event fixture. | Model |
| P-13 | An injected browser storage failure preserved the previous snapshot. | SQLite event-write failure and rollback pending |
| P-14 | Released data survived a browser reload. | Reopen a database with pending and published records later |
| P-15 | No database restore was attempted. | Pending · compare both views after an independent restore |

These observations are browser or JavaScript equivalents only. The report’s separate 15 service-test results belong to sample version 1.0. They have not been carried forward as backend passes for this build.

**Evidence files** · Run the two Node suites and browser scripts listed in the project README. The screenshot set under `docs/screens` shows the role decisions and examples. The tests use `model.js` for the sample, `policy.js` for hypothetical inputs and `checks.js` for the role-specific display. Every decision still needs independent review against the authoritative university policy.

## Service boundary for the next implementation stage

| Operation | Required inputs | Required response |
|---|---|---|
| Read the selected view | `GET /view?actor=S01` or another sample identity | Only the actor’s offerings and records. Only R01 receives the event list. A student receives a value only after release. |
| Register | `POST /action` with actor, register and code | ID, Registered and version 1 on success |
| Submit or resubmit | Actor, submit, enrolment ID, expected version and mark | Submitted with the next version |
| Return | Actor, return, enrolment ID, expected version and trimmed reason | Returned with the next version |
| Publish | Actor, publish, enrolment ID and expected version | Published with the next version and a locked record |

The browser calls `Model.view` and `Model.apply` directly. The proposed service must re-evaluate eligibility, assignment, state and version inside the write transaction. Report §3.5.5 specifies HTTP 400 for invalid input, 403 for disallowed operations, 409 for conflicts and 503 for storage failure. The browser model uses corresponding error categories without sending HTTP requests. Use a trusted authenticated identity for any real deployment.

## Open decisions for the day 5 review

The report makes these policy decisions provisional. Record an actual reviewer, decision date and evidence before treating any as approved. Roles below are proposed owners.

| ID | Decision needed | Owner | Current choice and affected checks |
|---|---|---|---|
| D-01 | Which time zone, opening and closing instants, add/drop deadlines and clearance sources apply? | Registrar | Fixed term. Preview uses status inputs. BR-01, TC-07/09/11. |
| D-02 | Does D satisfy every prerequisite and how should equivalent courses and repeats be treated? | Registrar with academic departments | Seeded prior pass. Proposed D threshold. BR-02, TC-08/14/15. |
| D-03 | Who approves credit overloads or underloads, and which timetable overlaps are permitted? | Registrar with department heads | 12–24 inclusive and clash flag in examples. BR-03/04, TC-09/24. |
| D-04 | Which component maxima, weights, precision and grade scale apply to each programme? | Academic board and Registrar | Single integer in the sample. Separate Table 15 calculator. BR-05, TC-13–15/24. |
| D-05 | Which reviewer can return work, how much feedback is required and which decisions expire after an edit? | Registrar and department heads | Required 1–300 character feedback in the sample. Two-stage approval only in the example. BR-06/07, TC-16. |
| D-06 | Who authorises post-publication amendments, preserves old values and reviews audit retention? | Registrar and ICT | Direct edits locked. No amendment service. BR-08, TC-16/19, I2. |
| D-07 | What access inventory, recovery targets, evaluation devices and evidence are approved? | ICT and test lead | Demo identities and browser checks only. P-13–15, TC-20–23, I1/I2. |

**Review outcome** · The requirements and examples are ready for a System Requirements Review. The analyst records agreed priorities and decisions against this candidate. Phase 3 can then compare a dashboard-first route with a compact task list using the same registration, correction and outdated-review tasks.

**Sources** · Group 1 Academic Management Report, §§3.1–3.2, 3.4–3.6, 4.2–4.4 and 7.6. Tables 4–9, 13–19, 21–22 and 31. The report supplies the academic examples and the verification routes. The Phase 2 interface, local test evidence and proposed decision owners belong to this build.
