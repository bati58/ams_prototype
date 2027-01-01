# Phase 5A · Critical Design Review

**Academic Management System · Group 1 · Adama Science and Technology University**  
**Day 10 review candidate** · Student, Instructor and Registrar · One sample term

**Recommendation.** The three-role browser design is ready for a team walkthrough. Proceed to the Python and SQLite sample once the team confirms the action sequence, draft behaviour and field rules below. Human approval and production readiness remain open.

The review uses the updated Group 1 report, especially §§3.4.5–7, 3.5.1–6 and 3.6.1–2, Tables 12, 13, 16 and 17, the P-01–P-15 checks and the day 10 review criteria. See the [Phase 4 role and interface map](Phase-4.md), [requirements register](Phase-2.md) and [tested request examples](Interface-examples.json).

## Run the review

1. Open the prototype and choose **Design review** under **Prototype** in the sidebar. On a phone choose **More → Design review**.
2. Choose Student, Instructor or Registrar. Each role offers eight cases. Selecting a case creates temporary records with the same rules and forms used in the normal prototype.
3. Select **Cases** to pick another situation, the restart icon to repeat the current case or **Exit** to return to the previous sample. Close any open panel first. An unsent draft prompts you to keep editing or discard it.
4. Use the [24-case worksheet](Review-cases.csv) to record what the participant saw. Use [the visual comparison](State-review.html) for the phone, tablet and desktop reference screens.

**Practice data is temporary.** The rehearsals use S01, I01 and R01. They leave both saved academic samples unchanged. Returning to a sample reads its latest state, which could include changes made in another tab. Reloading the browser starts in My sample as S01. Theme preferences may persist across cases.

### Three useful walkthroughs

| Role | Try this | Expected evidence |
|---|---|---|
| Student | Start **Last place taken**. Select **Find eligible courses**. | The failed request adds no event for Hana. CSE220 is available. CSE210 is full and CSE310 requires a prior pass. |
| Instructor | Start **Failed save**. Wait for the first attempt to fail. Inspect the previous 78 and revised 82, then retry. | The draft remains available. A success receipt appears after a single resubmission at v4. |
| Registrar | Start **Outdated decision**. Compare v2 and v4. Reload v4, check the latest submission and confirm publication. | The old request adds no event. Publication creates v5. The record locks and its history contains five events. |

## Component states

| State | What the user sees | Allowed next step and invariant |
|---|---|---|
| Opening or refreshing | A loading message, labelled placeholders and no stale counts. | In the loading rehearsal, **Finish loading** completes the read. Refreshing an account uses a new read. A late response cannot replace another identity or sample. |
| Ready | The selected role’s dashboard, tasks and scoped lists. | Inspect a record or start a permitted action. Searching, opening and cancelling leave records unchanged. |
| Empty | A specific explanation, a relevant next action and **Refresh**. | An empty set has no search or sort controls. An empty review queue can direct the Registrar to history. |
| No matches | The current search or filters and a way to remove them. | **Clear filters** restores the list without changing a record. |
| Read unavailable | A recovery panel with **Retry**. | Read the same sample again. A failed read supplies no placeholder grades, courses or counts. |
| Saved data damaged | A warning that the saved sample needs attention. | Retry, inspect the other sample or explicitly confirm a reset. The damaged value stays untouched until an intentional replacement. |
| Ineligible or locked | A named blocker such as a missing pass, full class or released result. | Inspect the rule, find another course or inspect history as allowed. Published work has no direct edit. |
| Invalid input | The field receives focus with a specific explanation. | Correct the input. A zero mark is valid. Whitespace alone is never a return reason. No command is sent. |
| Editing or reviewing | A person, course and current state, with staff version and relevant mark. | Review, change the entry or cancel. Leaving a populated mark or reason asks for confirmation. **Keep editing** preserves the exact text in the open form. |
| Saving | A pending label and disabled decision controls. | Wait for the outcome. Repeated activation while saving has no additional effect. A fast local save may complete before a spinner is painted. |
| Save failed | A message above the actions and **Retry save**. | The original snapshot remains intact. Retry reads the latest record and rechecks the version. Closing an unsent edit still protects the draft. |
| Stale | The old and current versions where available, or the lost-seat explanation. | Reload the current submission or find eligible courses. A stale decision never retries automatically. |
| Saved | A receipt names the course and person, with a next action. Staff also see the accepted version. | The affected lists and counts reflect the new state. A student sees the mark only after publication. |

The initial page has a loading fallback. **Demo identity → Refresh records** can refresh the current account. **Design review** deliberately pauses or delays selected requests so the busy, failed and recovery states can be observed. These delays are illustrative. They provide no measurement of network performance.

## Form decisions and data constraints

| Action | Checks before saving | Confirmation and outcome |
|---|---|---|
| Register | A listed offering, previous pass where required, no duplicate and at least one place remaining. | The student reviews the course, identity, instructor and seat count. Confirm rechecks availability. Only acceptance creates Registered v1. |
| Submit or correct | Only the assigned instructor can edit Registered or Returned work. One integer mark from 0 through 100 is required. | The review shows the candidate mark and, for a correction, the previous value and feedback. Submit creates the next Submitted version. |
| Return | The Registrar must have the current Submitted version. Feedback must contain text and fit the 300-character field limit. | **Review return** shows the student, course, current mark, version, recipient and trimmed reason. **Edit reason** preserves the typed draft. **Confirm return** keeps the old mark and enables correction. |
| Publish | The Registrar must hold the latest Submitted version. | The final panel names the owner and shows the mark, version and consequence. **Confirm publication** releases and locks the result. |
| Reset sample | Select the dataset and review its name. | Cancel keeps both datasets. Confirm replaces just the selected sample. A failed reset keeps the previous copy. |

The 300-character limit is a prototype design choice. The browser measures the original field length and trims the reason before submission. The team should agree on Unicode length handling before the service is built. Only accepted decisions enter the sample event history. Historical numeric values cannot be reconstructed from the event table alone.

### Reference sequence

```mermaid
sequenceDiagram
    participant S as Student S01
    participant A as Sample record
    participant I as Instructor I01
    participant R as Registrar R01
    S->>A: Confirm CSE210
    A-->>S: Registered v1
    I->>A: Submit 78 against v1
    A-->>R: Submitted v2
    R->>A: Confirm return with feedback
    A-->>I: Returned v3
    I->>A: Compare 78 and 82, resubmit
    A-->>R: Submitted v4
    R->>A: Attempt to publish v2
    A-->>R: Conflict, reload v4
    R->>A: Confirm publication of v4
    A-->>S: Published v5, 82 out of 100
```

The rehearsal starts from one empty term. Only S02 has a previous CSE210 pass. I01 owns CSE210 and CSE220 with capacities of one and three respectively. I02 owns CSE310 with two places and CSE210 as a prerequisite. The full guided exercise uses the return comment “Please check the laboratory total.” S02 cannot see S01’s result.

## Service handoff

The current build uses JavaScript and browser storage. In Phase 5B the local service should own the permission, capacity and version checks. The browser should send the version it actually reviewed. The current local statuses mirror the report’s planned HTTP outcomes.

| Operation | Fields or failure | Client behaviour |
|---|---|---|
| `GET /view?actor=S01` | Scoped `offerings`, `rows` and Registrar-only `events` | Render only the active identity’s response. Use the unavailable state on failure. |
| `POST /action` | `actor` and `action` plus `code` for registration, or `id` and `version` for subsequent changes. Submit adds `mark`. Return adds `reason`. | A success returns `id`, `state` and `version`. Refresh the projected view before displaying confirmed counts. |
| 400 | A required field is invalid. | Return focus to the field, retain the input and explain the valid range. |
| 403 | A role or assignment does not allow the action. | Block the write and direct the user back to their own records. |
| 409 | An enrolment, seat, state or version has changed. | Offer the relevant fresh read. Require another explicit decision for a changed record. |
| 503 | A read or a confirmed failed write cannot complete. | Offer a retry for the same read or a known failed save. If the outcome of a future network request is unknown, reconcile with a fresh read before repeating it. |

The sample schema consists of `person`, `offering`, `passed`, `enrollment` and `event`. Use one unique student/course pair per enrolment and one event per enrolment/version. The latest event and row must agree. The server must check capacity and write the enrolment and event together in one transaction. The browser currently replaces one serialized snapshot and uses Web Locks where available. This covers cooperating tabs on one origin. Cross-device concurrency still requires service testing.

## Review findings and verification

| Finding | Implemented change | Verification |
|---|---|---|
| A damaged local save could be replaced with the original seed. | Distinguish absent, unreadable and inconsistent data. Permit replacement only through an explicit reset. | Inject a damaged snapshot, confirm it remains unchanged and retry after restoring a valid value. |
| Search and sorting appeared on empty queues. | Present the explanation and useful actions first. Keep search controls when a query hides existing rows. | Compare an empty registration list with a filtered roster. |
| A failed save could leave the recovery text below the fold. | Keep the error above the footer and make the scrollable record area keyboard focusable. | Inspect the 360 px failure view and run the accessibility check again. |
| Closing a correction could lose a draft. | Offer **Keep editing** or **Discard**. Return focus to the field on continuation. | Enter zero, press Escape and keep editing. Check for the exact value. |
| A return sent feedback from the editor immediately. | Add a separate confirmation naming the recipient, current version and submitted mark. | Edit the reason, review it again and confirm exactly once. |

### What is covered

- [Model, rules and browser-state tests](../tests/) cover 38 automated cases. The [new state tests](../tests/component-states.test.cjs) check damaged data, independent samples, failed writes and input boundaries.
- [Interactive state checks](../tests/states.cjs) exercise all 24 cases. Thirteen selected views are captured at 360, 768 and 1440 CSS pixels. The [responsive inventory](../tests/responsive.cjs) also checks all 21 role/page combinations at seven widths.
- [Workflow checks](../tests/workflow.cjs) cover the accepted path, concurrent registration, stale publication, reload and result ownership. [Policy checks](../tests/interface.cjs) keep illustrative rule examples separate from saved records.
- The tests use Chromium in emulated windows. Automated accessibility checks cover selected states. Physical devices, assistive technology, other browsers and unaided usability trials still require human review.

| Report coverage | Evidence boundary |
|---|---|
| P-01–P-05, FR-10–11 | The catalogue, capacity, prior pass, duplicate and two-tab tests cover the sample. A database race remains a Phase 5B test. |
| P-06–P-12, FR-02, FR-16–21, FR-25 | Selected-role checks, mark limits, correction, version conflict, publication, visibility, lock and event count run in the browser. HOD approval, authentication and authorised post-release revisions remain outside this sample. |
| P-13–P-15, NFR-04 | A forced failed browser write and reopening local data exercise client recovery. SQLite rollback, database reopen and backup restore remain open. |
| NFR-09–11 | A 360 px layout and keyboard paths are available for review. The ten-minute registration target, SUS score and full browser matrix remain unmeasured. |

## Decisions awaiting approval

| Reviewer | Decision or demonstration | Status |
|---|---|---|
| Student representative | Explain a blocked registration and find the published result without assistance. | Open |
| Instructor representative | Confirm the correction comparison, permitted mark format and draft behaviour. | Open |
| Registrar | Confirm return wording, feedback limit, version visibility and release authority for the sample. | Open |
| Implementation lead and tester | Confirm endpoint fields, transaction boundaries and the P-13–P-15 rollback and restore plan. | Open |

Keep the [review worksheet](Review-cases.csv) as a record of actual user observations. The report’s five-role university design and the existing PERN application remain separate from this classroom prototype.
