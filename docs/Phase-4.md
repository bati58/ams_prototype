# Phase 4 · Responsive interface and record design

**Academic Management System · Group 1 · Adama Science and Technology University**  
Preliminary Design Review, days 8–9. Prepared for team review. The browser prototype builds on the [Phase 3 navigation study](Phase-3.md) and [Phase 2 business rules](Phase-2.md).

## A two-minute review

1. Start in **My sample** as Hana, S01. Choose **Courses**, open CSE210 and check the available seat. Close the panel, then open CSE310 to compare the blocked prerequisite. On a phone, use **Refine** to show only eligible courses.
2. Switch via **Demo data → Worked example**. This opens R01. Go to **Review queue** and review S01 in CSE210. Expand **Record history**. The latest submission is 82 at v4. Try the outdated v2 decision and reload v4. Closing the panel leaves the mark unpublished.
3. Switch **Demo identity** to I01. Select **My classes → Computer Networks → Returned**. Choose **Correct**, enter 75 in place of 67 and select **Review mark**. The comparison is local until **Resubmit mark**. Use **Edit mark** or cancel to keep the example unchanged.
4. Switch to S02 and open **My results → Computer Networks**. The released 91 belongs to S02. The correction for S01 is private. **Back to my sample** returns to the other dataset.

The worked example and fresh sample are independent. The worked example has four enrolments and eleven events. The full rehearsal in the [README](../README.md) starts from empty records and produces five accepted events.

## What changed on screen

| Area | Larger windows | Phones and compact windows |
|---|---|---|
| Navigation | Collapsible sidebar, active page and workload counts. The header includes portal search, theme and current identity. | Below 960 px the sidebar becomes a drawer. Up to 720 px a bottom bar offers Home, Tasks, Courses / Marks / Review and More. Opening a decision covers the dock. |
| Lists | The catalogue and assigned classes open as cards. Other record lists use sortable tables by default. The layout switch remembers a choice for that person and module while the page stays loaded. | Labelled cards keep the same values, order and actions. Up to 720 px, **Refine** expands class, status and sort controls as applicable. A summary and **Clear filters** stay available when narrowed. |
| Inspection | A right panel up to 518 px wide keeps the list behind it. A title or name opens details. The action at the end of each row opens the relevant form directly. | Up to 560 px the panel fills the viewport. The title and actions stay visible while the content scrolls. Closing with the close button or Escape returns focus to the original control when it still exists. |
| Input | Marks have a live check, a progress bar and an explicit review step. The correction screen compares the previous and proposed values. | Numeric input requests the number keypad. Return feedback has a live character counter. Going back within the review preserves the draft. Cancelling or changing identity discards it. |
| Feedback | Each successful change shows a receipt and a link to the next list. Rejected decisions explain the recovery action. | Empty queues offer a relevant next step. A no-match state offers to clear filters. Stacked policy forms link between the inputs and the decision. |

The table switch is available at 850–959 px with the sidebar tucked away and from 1130 px with it present. At 960–1129 px the open sidebar leaves less space, so records use cards. The event history remains an ordered timeline in every layout. The same table supplies the cards and full rows, which keeps their values synchronised. Search terms combine across names, identifiers, courses and relevant statuses. Counts update after text and class filtering. Empty numeric fields sort last. Lists offer pages of 5, 10 or 20 when the original set exceeds five records.

### Screen evidence

Open [Screen review](Screen-review.html) to compare devices or enlarge a capture. All images below are browser captures of fictional records. The wider panels deliberately dim the underlying list.

| Interaction | Phone · 360 | Tablet · 768 | Desktop · 1440 |
|---|---|---|---|
| Student course catalogue | [Phone](screens/phase4/catalogue-360.png) | [Tablet](screens/phase4/catalogue-768.png) | [Desktop](screens/phase4/catalogue-1440.png) |
| Student published result | [Phone](screens/phase4/published-result-360.png) | [Tablet](screens/phase4/published-result-768.png) | [Desktop](screens/phase4/published-result-1440.png) |
| Instructor class list | [Phone](screens/phase4/class-list-360.png) | [Tablet](screens/phase4/class-list-768.png) | [Desktop](screens/phase4/class-list-1440.png) |
| Instructor class breakdown | [Phone](screens/phase4/class-detail-360.png) | [Tablet](screens/phase4/class-detail-768.png) | [Desktop](screens/phase4/class-detail-1440.png) |
| Instructor correction | [Phone](screens/phase4/correction-360.png) | [Tablet](screens/phase4/correction-768.png) | [Desktop](screens/phase4/correction-1440.png) |
| Registrar review | [Phone](screens/phase4/review-360.png) | [Tablet](screens/phase4/review-768.png) | [Desktop](screens/phase4/review-1440.png) |
| Registrar return | [Phone](screens/phase4/return-360.png) | [Tablet](screens/phase4/return-768.png) | [Desktop](screens/phase4/return-1440.png) |
| Registrar event history | [Phone](screens/phase4/history-360.png) | [Tablet](screens/phase4/history-768.png) | [Desktop](screens/phase4/history-1440.png) |

For the fresh starting state, open [S01’s catalogue](screens/phase4/student-courses-1440.png) and [the registration confirmation](screens/phase4/registration-1440.png).

## Screen and permission map

The updated Group 1 report distinguishes the three-role local sample in §§3.5.1 and 3.5.5–6 from the university design in Table 12. This phase implements the sample’s Student, Instructor and Registrar views. Instructor corresponds to Lecturer in Table 12. HOD approval, administrator functions, dropping courses, timetable editing, transcripts and authorised changes after publication belong to the larger design. Illustrated policy examples cannot change a saved enrolment.

| Shared page, present for each of the three roles | Actions and read boundary |
|---|---|
| Dashboard | Open a metric, chart legend or work item. The destination uses the selected identity’s course and record scope. Charts show counts from this term only. |
| My tasks | Choose ready, waiting, blocked or completed work. Titles open the underlying course or record. The main button starts the permitted action. An optional preference sets the starting page for this person. |
| Rules & checks | Inspect the current sample or test a separate policy scenario. Current-record actions use the same forms as the lists. Policy inputs and calculator reset are local and never create events. |

| Student module | Visible records | Available actions |
|---|---|---|
| Courses | All three offerings, instructor, places remaining, prior-pass requirement and own eligibility | Inspect the course, confirm an eligible seat, inspect the blocking rule or find alternatives. |
| My registrations | Confirmed places for the selected student | Inspect the course, move to results or browse more courses. |
| My results | Own registrations with a released mark or “Awaiting publication” | Inspect a released result or place. Draft marks, versions, return reasons and other students stay out of this view. |

| Instructor module | Visible records | Available actions |
|---|---|---|
| My classes | Assigned offerings only, with enrolment and outstanding marking counts | Inspect the class, then open all students or a specific status. |
| Class lists | Assigned enrolments, current status, mark and version | Filter by class and status together. Open the student’s record or act on editable work. |
| Mark entry | Registered enrolments in assigned classes | Enter a whole mark from 0 to 100 inclusive, review, edit or submit. |
| Returned | Assigned corrections, feedback, previous mark and current version | Correct, compare and resubmit. |
| Submitted | Assigned submissions awaiting a decision | Inspect only. A return is necessary before another submission. |

| Registrar module | Visible records | Available actions |
|---|---|---|
| Review queue | Current submitted records and relevant past returns | Inspect version and history. Require a reason to return or confirm publication separately. |
| Returned | Records awaiting instructor correction | Inspect feedback, version and history. |
| Published | Released results | Inspect the locked result and its history. |
| Event history | Accepted academic events in sequence, with actor and UTC time | Search by student, course, actor or version. Filter by state, reverse time order, page through events or open the selected record’s full history. |

These nine shared destinations and twelve role-specific ones give 21 role/page combinations. The demo selector, guided walkthrough and dataset reset are prototype utilities. Search, sort, filter, layout, pagination, chart exploration, field validation and read-only inspection have no academic write operation.

## From the browser to the proposed service

The downloadable build runs in the browser. It uses the existing sample storage keys and a JavaScript state model. The report’s Python and SQLite design defines the next implementation boundary. The virtual identity in the sample is under user control. Anyone with the browser can inspect the underlying fictional data.

```mermaid
flowchart LR
    U[Dashboard, records and forms] --> V[Role-specific view]
    V --> L[RecordSets and Workspace]
    L --> U
    U --> C[Confirm an action]
    C --> A[RecordSets.action]
    A --> M[Model.apply]
    M -->|Success| S[(Browser sample)]
    S -->|Model.view| V
    M -->|Refusal| E[Explain and recover]
    E --> U
```

| Visible action | Browser today | Python service planned for the sample | SQLite records in report Table 13 |
|---|---|---|---|
| Load a portal, switch actor, refresh or reload a conflict | Read a fresh `Model.view`. Build lists from the scoped response. | `GET /view?actor=S01` or the selected demo actor. Determine ownership and assignment before returning data. | `person`, `offering`, `passed`, `enrollment` and Registrar-only `event` rows |
| Confirm registration | Send the course code with the active student. | In a write transaction check prior pass, duplicate and remaining capacity again. Derive the student from the actor. | Read `offering` and `passed`, inspect existing `enrollment`, insert one enrolment and one event. |
| Submit a first or corrected mark | Include the loaded version and the reviewed integer. | Check assignment, version, state and mark. Restrict the change to Registered or Returned work. | Read assigned `offering`, conditionally update `enrollment` and insert an event. |
| Return a submission | Trim the reason. The sample accepts 1–300 characters. | Check Registrar, Submitted state, version and reason. Keep the existing mark for correction. | Update `enrollment` and insert an event with the reason. |
| Publish a result | Confirm the student, course, current mark and version. | Check Registrar, Submitted state and current version. Refuse direct edits to published work. | Update `enrollment`, insert an event and expose the result on the owning student’s next read. |
| Edit before submission, cancel, search, sort, filter, test policies, change theme or layout | Update local controls or preferences. No academic write. | No action request. A fresh read is sufficient when needed. | No changes. |
| Test an outdated decision | In the worked example supply the earlier submission version with an otherwise normal publication action. | Apply exactly the same current-version check. | No change and no new event on refusal. |
| Reset a demo dataset | Replace only the selected browser sample after confirmation. | Keep fixture reset separate from academic commands and unavailable to real accounts. | Future test setup only. |

The local browser requests a Web Lock where supported, reads the latest snapshot, applies a permitted change and saves the record and event together. The lock only coordinates cooperating tabs in one browser origin. The service should perform the equivalent change inside one SQLite transaction. Use a unique student/course pair for this single-term sample, a unique enrolment/version pair for events, a positive capacity and foreign keys. An update that affects no row at the expected version must roll back. Read fresh data after a successful write and discard responses from an earlier identity.

### Data exchanged by the proposed endpoints

`GET /view` uses three arrays corresponding to `Model.view`. The following names describe the browser’s current projection. Styling attributes and the fictional person directory are local presentation data.

- **offerings** carries `code`, `title`, `capacity`, `instructor`, optional `prerequisite` and `left`. Students also receive `registered`, `qualified` and `status`. Map `icon` and `tone` locally.
- **rows** carries `id`, `code`, `student`, `state` and `mark`. Before release the student receives Registered with a null mark. Staff see the current `version` and `reason` within their permitted scope.
- **events** carries `seq`, `id`, `actor`, `state`, `version`, `reason` and `time` for the Registrar. Other roles receive an empty collection. The event records decisions. Reconstructing prior numerical marks would require the extended history in §3.5.2.

`POST /action` accepts one of the four request shapes below. The [JSON examples](Interface-examples.json) replay the full sequence against the current model in [the contract test](../tests/contract.test.cjs). Response bodies are proposed mappings for the future service.

| Action | Required fields | Successful state |
|---|---|---|
| `register` | `actor`, `action`, `code` | Registered at v1 |
| `submit` | `actor`, `action`, `id`, `version`, `mark` | Submitted at the next version |
| `return` | `actor`, `action`, `id`, `version`, `reason` | Returned at the next version |
| `publish` | `actor`, `action`, `id`, `version` | Published at the next version |

Success returns `id`, `state` and `version`. The browser model uses local error statuses. The service should map those to HTTP and supply a readable message. Form drafts, selected filters, presentation labels and cached history stay in the browser.

| Status | When it occurs | Recovery |
|---|---|---|
| 400 | Missing or out-of-range mark, fractional mark or empty return reason | Keep the form open. Identify the field and explain the permitted input. |
| 403 | Wrong role, unknown actor or unassigned instructor | Refuse the action. Recheck the selected identity and scope. |
| 409 | Duplicate, prerequisite, last seat, newer version, wrong record state or locked release | Offer eligible courses, reload the latest submission or refresh the list. Never retry publication automatically. |
| 503 | A write fails | Keep the prior record and history. Explain that nothing was saved and allow retry. If storage is unavailable on startup, a banner identifies the memory-only session. |

```mermaid
stateDiagram-v2
    [*] --> Registered : S01 confirms CSE210, v1
    Registered --> Submitted : I01 submits 78, v2
    Submitted --> Returned : R01 requests a check, v3
    Returned --> Submitted : I01 resubmits 82, v4
    Submitted --> Published : R01 confirms current v4, creates v5
    Published --> [*]
```

Trying to publish v2 after v4 exists produces a conflict. The record stays at v4 and the event count stays at four. A valid v4 publication creates the fifth event. Only S01 sees the released 82 for this enrolment.

## Verification and decisions for the next review

| Check | Evidence and boundary |
|---|---|
| Model and view contracts | The [unit tests](../tests/) cover 30 cases. They include combined filters, zero and unmarked values, event paging, the action field lists and the five accepted transitions. |
| Responsive inventory | [Responsive checks](../tests/responsive.cjs) visit each of the 21 destinations at 360, 768, 850, 960, 1024, 1130 and 1440 CSS pixels. The layout assertions measure document, panel, control-group and record widths. This includes both sides of the change from drawer to sidebar. |
| Interaction | At 360, 768 and 1440 px the script opens class details, follows a status into the class list, tests the correction comparison and restores focus on dismissal. It also retains an unsent return reason, pages through the 11-event example and opens one enrolment’s history. |
| Academic workflow | The [walkthrough](../tests/workflow.cjs) covers the last place, prerequisites, invalid fields, correction, a stale publication, the five-event history and the correct result owner. Two open tabs exercise competing registrations on the same origin. |
| Interface comparison | The [design test](../tests/design.cjs) repeats the Phase 3 comparison with the new panels and lists. Dashboard and My tasks lead to the same result. The [policy test](../tests/interface.cjs) also checks storage failure and isolation of the examples. |

### Findings during refinement

- On a 360 px phone, showing every filter above the list pushed the first action below the bottom bar. The collapsed Refine controls now leave the first action visible in the captured course and roster lists.
- A long prerequisite badge exceeded its available width on the tablet by four pixels. Allowing room for the text and a second line removed the fixed-width dependency.
- The class list can include one student more than once across courses. Its count describes enrolment records. A course filter isolates a single roster.
- History lists decisions and reasons. The instructor sees a before-and-after comparison while editing. Releasing a result never offers a direct edit.

### Team review still required

1. Ask a student to find a blocked course and explain what qualifies as a prior pass. Ask an instructor to correct the right student’s mark from the assigned list. Ask the Registrar to identify a stale submission without coaching. Record observed difficulty, recovery and final result.
2. Verify focus, the software keyboard, zoom, touch targets and screen reader announcements on physical devices. Chromium viewport simulation and automated checks cover only part of accessibility and device behaviour.
3. Confirm the illustrative policy values, return-reason length, role permissions and proposed field names before interface sign-off. Reconcile the full system’s post-publication correction history with FR-21 and FR-25.
4. In Phase 5A, review the empty, busy, invalid, blocked, stale, storage-failure and released states with the team. In Phase 5B, connect the sample Python service and SQLite transaction. Real identity, ownership checks and protection of personal data require the separate full-system implementation.
5. Treat the report’s three-second budget as a future test target. §3.4.7 allocates 1.2 seconds to network transfer, 1.0 to rendering, 0.5 to application logic and 0.3 to data access. Time the client request and rendering separately under load. The local page provides no evidence of server performance.

**Reference material.** Group 1 Academic Management System project report, §§3.4.4–3.5.6, Tables 12 and 13, and [the phase roadmap](Roadmap.md). The [requirements matrix](Requirements.csv) retains the distinction between sample behaviour and proposed university functionality.
