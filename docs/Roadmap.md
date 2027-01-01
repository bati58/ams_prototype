> **Current release** · See [Phase 7.1](Phase-7.md) for the local sign-in flow, verification commands and handover. The design decisions below record earlier stages.

# AMS prototype implementation plan

**Group 1, Adama Science and Technology University**  
Introduction to Systems Engineering (SEng4303)

Design the demonstration around one question. **Can a student, an instructor and the Registrar trust the same academic record?** Follow S01 from the last place in Database Systems to a published mark of 82. Show how the system prevents a second booking and rejects an outdated publication decision.

## What the team will deliver

| Scope | Commitment |
|---|---|
| Classroom prototype | One computer, one term, three roles, five fictional identities and three offerings. Provide a course list, a class list with mark entry, a Registrar queue and a private student result view within the selected demo identity. |
| Design package | A screen map, desktop and phone layouts, a shared component set, an interaction specification, the runnable sample and a repeatable demonstration with evidence. |
| Later university service | Authenticated accounts, five roles, departmental approval, grade calculations, transcripts, timetables, notifications and reports require separate implementation and verification. |

## Four weeks with a review after each step

| When | Phase and work | Decision |
|---|---|---|
| Days 1–5 | 1 and 2. Reconfirm the problem, role needs and checks. | Agree what the sample must prove. |
| Days 6–10 | 3, 4 and 5A. Sketch, compare, specify and test the design on paper. | Approve the screens and state changes. |
| Days 11–15 | 5B. Build or refine one working part each day. | Rehearse on a fresh copy. |
| Days 16–20 | Integrate, observe users, correct defects and demonstrate. | Record what passed and what is still open. |

> **Phase 5A status.** The [Critical Design Review](Phase-5A.md) includes an interactive rehearsal, [39 reference captures](State-review.html) and [24 observation cases](Review-cases.csv). Human review is open. The [Phase 4 data map](Phase-4.md) remains the service handoff. Python and SQLite integration belongs to Phase 5B. The separate PERN application is unchanged.

The report describes prior sample runs. This plan schedules a new design review and verification pass. The browser checks listed in the [project guide](../README.md) apply to the interactive screens only. Integration checks remain open. Screen layouts, colours and interaction refinements are recommendations.

*Source. Group assignment and Project Guidelines. Report sections 2.3–2.5, 3.6 and 7.4.*

---

**Weeks 1 and 2**

# Prepare the design for implementation

Reuse the analysis in the report. For each review, bring the listed artifact, record the decision and assign an owner to unresolved questions. Keep the same identifiers from the requirements through the tests.

## Design phases and decisions

| Phase and days | Work and accountable lead | Exit evidence |
|---|---|---|
| 1. Needs, 1–3 | The analyst sketches how S01 wins a seat, how S02 learns it is full and how I01 handles a returned mark. The Registrar reviews the risk of publishing an old copy. | Day 3 Needs Review. Three task stories, exception paths and a register of provisional decisions. |
| 2. Requirements, 4–5 | The analyst maps needs to screen actions, service rules and P checks. Mark every target-only capability as deferred from the sample. | Day 5 System Requirements Review. Every sample action has an outcome, one owner and a check. |
| 3. Concept, 6–7 | The design lead compares a role-specific start page with a compact task list. Walk through the same three tasks in both. Keep the report’s three-tier architecture. | Day 7 System Design Review. Select the clearer route using wrong turns, missing information and recovery steps. |
| 4. Preliminary design, 8–9 | The interface and data designers sketch 360 px and desktop views. Map each visible action to the browser, Python service and SQLite record. | Day 9 Preliminary Design Review. Agree navigation, role access, shared components, JSON fields and error responses. |
| 5A. Detailed design, 10 | The developer and tester specify normal, loading, empty, blocked, returned, stale and published states. Assemble a clickable walkthrough using fictional data. | Day 10 Critical Design Review. Approve screen text, version checks, data setup and acceptance cases before construction. |

## A practical traceability check

| Stakeholder question | Partial target link | Evidence in the sample |
|---|---|---|
| Did I get the last place? | N-01, FR-10/11, M4 | P-01–05. Compare seat count, receipt and roster. |
| Can I correct my own class? | N-03, FR-16/17, M6 | P-06–09. Verify assignment, mark and reason. |
| Can an old review release a mark? | N-02/05/07/11, FR-02/19/20/21/25, M6 and XC | P-10–15. Verify version, visibility, lock and recovery. |

These links explain design intent. The report’s complete matrix contains 13 needs, 25 functional and 15 non-functional requirements. Sample checks cover parts of the target requirements.

*Source. Project Guidelines. Report tables 4–9 and 31, figures 2 and 3.*

---

**Week 3   /   Day 11   /   Phase 5B**

# Build the shared interface and data

**Interface and data developers** lead this step. Start with a single local page that changes according to the selected fictional actor. Keep the current role, actor identifier and demonstration status visible throughout.

## One layout with three workspaces

| Actor | Navigation | First useful information |
|---|---|---|
| Student S01 or S02 | Courses, My registrations, My results | Available courses and specific reasons a choice is blocked. |
| Instructor I01 or I02 | My classes, Marks, Returned | Assigned class list and any correction that needs attention. |
| Registrar R01 | Review queue, Published, Event history | Current submission, version, allowed decision and history. |

Use a compact left navigation on desktop and a labelled menu on phones. Make each summary count open the matching list. Switching the demo actor must immediately clear the previous view, draft fields and open panels. Ignore late replies for the old actor. Display “Demo identity” beside the selector. A selector cannot authenticate a person.

## Visual language and interaction rules

- Use a deep navy navigation area (#142A46), a blue primary action (#1855C5), white working surfaces and a light canvas (#F3F6FA). Reserve amber for work needing attention and green for confirmed outcomes. Always write the status in words.
- Use a local system font, 16 px body text, 24–28 px page titles, 8 px spacing steps and 12 px panel corners. Use one primary action per task. Keep illustrations small enough to leave the working content visible.
- Support keyboard operation, visible focus, labelled inputs, 44 px touch targets and 4.5 to 1 normal-text contrast. Announce status changes, return focus after dialogs and respect reduced motion. Avoid remote fonts, heavy chart libraries and unnecessary requests.
- Prefer a seat count, a filtered review count or a version timeline to a decorative chart. There is only one term. No GPA trend can be inferred from it.

## Starting data for P-01

| Offering | Instructor | Capacity | Prerequisite |
|---|---|---|---|
| CSE210 Database Systems | I01 | 1 | None |
| CSE220 Computer Networks | I01 | 3 | None |
| CSE310 Advanced Databases | I02 | 2 | CSE210. Only S02 has the prior pass. |

> **Day 11 checkpoint.** A fresh sample yields exactly these offerings. Switch through all five actors without carrying one actor’s data into the next view. Save desktop and phone captures.

*Source. Report tables 2, 13, 16 and 18. Visual specifications are proposed design choices.*

---

**Week 3   /   Day 12   /   Phase 5B**

# Student registration and results

The student needs to know which course is available, whether a place was saved and when a mark can be read. Put the course name, seats and next action together. Keep a failed choice visible with its explanation.

**Student layout.** Demo identity S01. Place the three courses in a list with seat counts and eligible actions on the same row. On phones, put the reason directly under the blocked choice.

## Design the decision and the recovery

- **Select.** Show course, instructor, remaining places and eligibility. Show the missing CSE210 pass beside CSE310 for S01. Explain that a registration alone does not count as a pass.
- **Confirm.** Review the specific course, submit once and disable the button while the request is pending. A displayed seat count is indicative. Python rechecks the rule and reserves the seat in a single write transaction.
- **Resolve.** Show “Registered” only after confirmation from the service. For a lost seat, show “The last place was taken. Choose another course.” Refresh capacity and leave other options usable. A duplicate must never take another place.
- **Read results.** Show “Awaiting publication” until release. After R01 publishes, show 82 to S01 for CSE210. Keep hidden marks and internal review notes out of student responses and page content.

## Check the same record in two views

| Check | Expected observation on isolated test data |
|---|---|
| P-02 and P-03 | S01 registers for CSE210. One place becomes zero and I01 sees one entry. A second request changes neither the count nor history. |
| P-04 | S01 cannot take CSE310. S02 can take it using the supplied prior pass. |
| P-05 | Start two eligible requests for one seat together. One succeeds and one receives a conflict. There is exactly one enrolment and one event. |

> **Day 12 checkpoint.** Ask the student who missed the place to explain what happened and select an available course. Record what they say. A visible success message alone is insufficient evidence of a saved seat.

*Source. Report sections 3.2.5 and 3.6. Tables 16, 18 and 19.*

---

**Week 3   /   Day 13   /   Phase 5B**

# Instructor class list and mark entry

The Instructor is the lecturer in the report’s terminology. Give instructors a direct path from an assigned class to its registered students. Show a returned record first with the reason next to the mark field.

**Instructor layout.** Demo identity I01. Use the CSE210 heading and S01 row, a Returned v3 label, the Registrar feedback, the unsaved 82 field and Review and resubmit.

## Protect edits and make corrections clear

- **Open the roster.** I01 sees CSE210 and CSE220. I02 sees CSE310. Show the registered S01 row from the same enrolment used by the student view. Empty classes need a plain “No registrations yet” state.
- **Enter a mark.** Accept integers from 0 to 100, including zero. Treat an empty field as missing. Explain invalid input next to the field. Show the student, course and mark in the confirmation step.
- **Submit and return.** Submit 78 as I01. Lock the submitted row. After R01 returns it, display “Please check the laboratory total.” Let I01 revise the value to 82 and resubmit using the version opened for editing.
- **Handle conflicts.** If the record changes during editing, stop and offer “Reload latest”. Keep unsent input clearly separate from the saved version until reviewed. Do not overwrite the newer record automatically.

## Day 13 checks

| Check | Evidence to keep |
|---|---|
| P-06 | Accept 0 and 100. Refuse blank, decimal, negative and above-maximum input. Show that no invalid value becomes a saved mark. |
| P-07 | Confirm that the service enforces actor and teaching assignment. Only the Registrar may publish. A rejected action changes no record. |
| P-08 | After submission, R01 sees 78 at version 2. S01 sees no numeric mark. Check the student response as well as the screen. |

> **Day 13 checkpoint.** Capture the roster, invalid input and withheld result. Use the day 14 Registrar flow to verify the returned-state design and resubmission against the live sample.

*Source. Report sections 3.5.5 and 3.6. Tables 17–19.*

---

**Week 3   /   Day 14   /   Phase 5B**

# Registrar review and publication

The Registrar must know which version is open. Put course, student, current mark and version beside the decision controls. Make Return and Publish separate actions. Require a reason for a return and explicit confirmation to publish.

**Registrar layout.** Demo identity R01. If the open review is v2 and the stored record is v4, replace the publish action with a conflict message and Reload version 4.

## Rehearse the stale decision

| Action on CSE210 | Saved state | S01 can see |
|---|---|---|
| S01 registers | Registered v1 | A confirmed place |
| I01 submits 78 | Submitted v2 | No mark |
| R01 returns with a reason | Returned v3 | No mark |
| I01 resubmits 82 | Submitted v4 | No mark |
| R01 attempts to publish v2 | HTTP 409. Still Submitted v4 | No mark |
| R01 reloads and publishes v4 | Published v5, locked | 82 |

Open the original review in a second tab before returning the record. After the correction, attempt the earlier decision. Display “This review is out of date. Reload version 4.” Clear the stale confirmation and require a fresh decision. If the UI prevents the stale request, demonstrate the server rejection separately with the test script.

## Day 14 checks

- **P-09 and P-10.** Refuse a blank reason. Confirm the revised mark is 82. A rejected decision adds no event and leaves the newer submission intact.
- **P-11 and P-12.** Verify S01 sees the result and S02 does not. Prove direct editing is blocked. P-12 uses a separate three-event fixture. The correction walkthrough has five accepted events.

> **Day 14 checkpoint.** The reviewer can explain why the earlier decision failed and which version was published. This is a correction before publication. A formal amendment after publication belongs to the wider design.

*Source. Report tables 13 and 17–19. Figure 5 describes the full target workflow.*

---

**Week 3   /   Day 15   /   Phase 5B**

# Connect the screens and protect records

The application service decides whether an action is allowed. Keep the selected identity in the browser for demonstration only. A direct request must receive the same decision as a button click.

## Three logical tiers on one computer

| Tier | Responsibility and implementation detail |
|---|---|
| Browser | HTML, CSS and JavaScript render the selected view. Send the version that was open when the reviewer made the decision. Render confirmed state after each accepted change. |
| Python service | Check actor, instructor assignment, prerequisite, capacity, legal transition and current version as appropriate. Perform the check, write and event insert atomically. |
| SQLite store | Preserve person, offering, passed, enrollment and event. Enforce one student-course pair per term in this single-term sample and one event per enrolment version. Count available places inside the write transaction. |

## Interface contract from the report

| Request or outcome | Required behaviour |
|---|---|
| GET /view?actor=S01 | Return the selected actor’s permitted view. Clear the previous actor’s content before reading. Use the same route for other demo identities. |
| POST /action | Include actor and action. For registration send the course code. For submission send enrolment ID, version and mark. For return send ID, version and reason. For publication send ID and version. |
| Success | Use the returned ID, state and version to reconcile the page. Refresh the affected list and count. |
| HTTP 400 or 403 | Explain invalid input at the field. On a refused action clear restricted content and offer a return to the permitted workspace. |
| HTTP 409 or 503 | Explain whether a place was taken, a request was repeated or a version changed. On storage failure show an unavailable state and re-read before retrying any write. |

## Test Readiness Review

- **P-13.** Simulate an event-write failure on a temporary database. Both the registration and its history must roll back.
- **P-14.** Reopen the database and compare pending work and published results with the saved state.
- **P-15.** Restore into a separate disposable copy. Compare student and Registrar views. Keep the original demonstration database intact.

> **Day 15 checkpoint.** Record the source version, Python and SQLite versions, schema, fictional data, launcher, test scripts and current defects. The event table proves transitions. It cannot reconstruct earlier numeric marks on its own.

*Source. Report figure 3, sections 3.5.1, 3.5.5 and 3.6.3–3.6.5, tables 13 and 19.*

---

**Week 4   /   Days 16 to 20**

# Verify and present the sample

The report records 15 successful checks and 25 successful final-seat trials for the earlier sample. Repeat the checks on the redesigned build. Keep technical verification separate from observations of the people using it.

## Evidence and schedule

| Day | Work | Decision or evidence |
|---|---|---|
| 16 | The tester follows the documented setup on a clean copy. Use Python 3.10 or later with SQLite. Start with `python app.py` or the supplied Windows launcher. | Confirm sample files first. Run `python checks.py` against independent temporary databases. Record P-01 through P-15 separately. |
| 17 | Run `python trial.py`. Replay the correction and all 25 two-request trials. Record 100 sequential local reads. | In every trial expect one success, one 409, one roster entry and one event. Record local latency separately from browser and campus performance. |
| 18 | Observe the student, instructor and Registrar tasks below. Test keyboard, 360 px, tablet and desktop layouts, long errors and unavailable reads. | Attach observed outcomes, defects, before and after screens, and regression evidence. Re-run affected checks after fixes. |
| 19 | Hold the Operational Readiness Review. Reconcile the tested build with the guide and review open risks, recovery and support. | Decide which features may be demonstrated. Stop affected checks for severity 1. Severity 2 blocks release. Record owners for other issues. |
| 20 | Rehearse from a known fictional starting state. Deliver the tested source, setup notes, demonstration script, evidence and report. | Run the final-seat race separately from the deterministic S01 correction walkthrough. A race has no guaranteed winner. |

## Three questions for the walkthrough

1. **Student.** “The class is full. What happened to your request, and what can you do next?” Observe whether the student finds the answer without coaching.
2. **Instructor.** “Which record needs correction, and why?” Check whether the instructor finds the reason, changes 78 to 82 and recognises resubmission.
3. **Registrar.** “Which version is safe to publish?” Ask the reviewer to recover from a stale decision, publish the current version and reconcile five events.

> **Proposed demonstration gate.** Repeat all 15 checks and the 25 trials on the final sample. Explain and retest failures. A browser walkthrough and service tests provide different evidence. Formal university acceptance remains a later decision.

*Source. Report sections 4.1–4.6 and 7.4–7.8. Tables 18–20, 23 and 31.*

---

**Support and evolution**

# Close the project and plan the extension

## Lifecycle work to include in the handover

| Workstream | Deliverable and owner |
|---|---|
| Operation and support | The configuration lead records startup, safe reset on a separate copy, backup, restore and help contacts by role. A routine restart must retain the database. Rehearse a failed booking, a returned mark and an obsolete review. |
| Failure reporting and corrective action (FRACAS) | The tester records ID, build, effect, severity, reproduction steps, expected and actual behaviour and the affected check. Assign containment and a fix to an owner. Review cause, retest, check for side effects and close with evidence. |
| Retirement and evolution | The data lead inventories records, protects the old copy, maps fields, compares enrolment, version, owner and result, and tests retrieval. A mismatch stops migration. Record rollback and retention responsibilities. |
| Engineering management | The project lead records review decisions, owners, due dates, risks and change impact. Review high risks twice weekly. The document lead compares the final package, screenshots and claims with the tested build. |

## Later work for the five-role system

1. **Identity and structure.** Add real authentication, Administrator accounts, Registrar records, programme and term setup, departmental scope and verified policy settings.
2. **Registration and timetable.** Introduce the confirmed load limits, timetable, enabled clearance and add/drop rules. Where HOD approval is required, show Pending until the decision and release the reservation on rejection.
3. **Assessment and release.** Separate Instructor submission, HOD approval, Registrar approval and publication for the same version. Route a correction through fresh review. Add controlled amendments, grade computation, GPA and a personal transcript.
4. **Notices and reporting.** Introduce role-scoped dashboards, notices and reconciled reports. Add trends only when real comparable terms exist.

The updated illustrative target scale gives **65.9 = B− and 2.75 points** before rounding. At 70.0 it gives B. The classroom sample accepts one integer mark and does not issue letter grades. Confirm scale, pass threshold, repeats and approval authority before enabling the extended rules.

> **Separate release gate.** The university service needs evidence for all 22 Must requirements, all Must cases passing, at least 23 of 24 target cases passing, the six supplementary checks tracked, accepted five-role S-01 and no open severity 1 or 2 issues. TC-23 calls for at least 10 new users, unaided registration within 10 minutes, mean SUS of at least 68 and the required browser checks.

*Source. Project Guidelines. Report chapters 4–8, tables 14, 15, 22–26 and 28–31.*

---

**Team working copy**

# Work one phase at a time

The project lead updates this register as the team verifies the redesigned sample. Keep prior results in their original record. For each row write the owner, build, actual outcome and evidence path. Keep work awaiting a review distinct from verified requirements.

| Checkpoint | Required handoff | Project status |
|---|---|---|
| Phase 1, day 3 | [Role stories, last-seat and correction scenarios](Phase-1.md) | Browser prototype built · Team review pending |
| Phase 2, day 5 | [Sample traceability and outstanding policy decisions](Phase-2.md) | Candidate built · Policy decisions open |
| Phase 3, day 7 | [Chosen navigation and task flow](Phase-3.md) | Both routes tested · Human evaluation open |
| Phase 4, day 9 | [Responsive layouts, data and permission map](Phase-4.md) | Browser build tested · Preliminary Design Review pending |
| Phase 5A, day 10 | [Component states, acceptance cases and sample contract](Phase-5A.md) | Browser checks passed · Team review open |
| Phase 5B, day 11 | Shared interface, seed data and P-01 | Implemented in Phase 7.1. Repeat with checks.py. |
| Phase 5B, day 12 | Registration and P-02 to P-05 | Implemented in Phase 7.1. Repeat with checks.py. |
| Phase 5B, day 13 | Roster and marks, P-06 to P-08 | Implemented in Phase 7.1. Repeat with checks.py. |
| Phase 5B, day 14 | Return, stale decision and release, P-09 to P-12 | Implemented in Phase 7.1. Repeat with checks.py. |
| Phase 5B, day 15 | Recovery and P-13 to P-15, test readiness | Implemented in Phase 7.1. Repeat with checks.py. |
| Days 16–18 | Full repeat run, user observations, fixes and retests | Automated checks available. Participant observations remain with the team. |
| Days 19–20 | Readiness decision, demonstration and handover | Release packaged. Presentation laptop and team acceptance remain open. |

## Continue from a checkpoint

Use the earliest unfinished row. Read its preceding evidence. Work through that row only, produce the listed handoff and record the actual result. Mark a blocked dependency honestly. A static mockup can support design review but cannot verify server or database behaviour. Pause at the checkpoint for feedback before starting the next row.

**Source key.** Project Group_1 and 2 assigns the AMS topic. Project Guidelines supplies the lifecycle headings. The Group 1 Academic Management Report defines the sample, requirements and schedule. The section and table references in this plan use that report’s numbering.

*Source. Report sections 7.1–7.8. Review prompts and working status are proposed for this redesign.*
