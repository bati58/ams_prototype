# AMS Phase 3 · Design evaluation and refinement

**Group 1 · Adama Science and Technology University · SEng4303**  
**Day 7 System Design Review** · Proposed design, ready for stakeholder walkthrough.

## Recommendation

Start with **Dashboard**. It explains the term, the person’s role, available work and the consequences of each decision. Keep **My tasks** one click away. Let each demo identity choose that compact view as its own start page. Both views open the same forms and read the same records.

The comparison found the same number of actions for the main scripted tasks. The choice depends on the information a user needs. A student comparing courses benefits from the dashboard’s eligibility breakdown. An instructor returning to a correction can read the reason in My tasks. The Registrar can inspect a decision alongside recent events on Dashboard or work through the review list in My tasks.

The report’s §3.3 trade study compares **system architectures**. It favours Concept B, with scores of 4.40 and 4.30 under the two weightings. The comparison below addresses the **starting screen**. We retained the report’s intended browser, application and relational storage architecture for the later service build. Phase 3 runs locally in the browser with the existing JavaScript model and browser storage.

## Try both starting screens

1. In **My sample**, open Dashboard and check Database Systems. Open My tasks to see the same available seat. Confirm the registration once. Both views update.
2. For a prefilled example, choose **Demo data → Worked example**. R01 opens with a corrected CSE210 submission. Inspect **Review → Record history**. Testing the earlier v2 decision must leave v4 available.
3. Select I01 in **Demo identity**. The worked example has a separate CSE220 correction. Compare the feedback under **Needs attention** and **My tasks**.
4. Choose **Set as start page** in My tasks. Switch to another identity and back. The choice follows the identity. Choose **Opens first** on the task page to restore Dashboard. A reload starts as S01 in My sample.
5. Use **Back to my sample** to return to your own records. A dataset reset changes records in that dataset. It leaves display preferences intact.

## Design comparison

| Criterion | Dashboard | My tasks | Design decision |
|---|---|---|---|
| Student loses the last seat | Full appears on the course row. The chart opens other eligible offerings. | The blocked row says all seats are taken and offers Details. | Both paths open a reason and a direct route to eligible courses. |
| Instructor receives a correction | Needs attention precedes the class summaries. The reason is visible before the form opens. | Returned work comes before untouched registrations. Each row names the student, class and version. | Show feedback in both views. Compare the old and proposed mark before sending. |
| Registrar sees a revised mark | The review queue shows the value, version and previous return. The latest events supply context. | The task names the version and return reason. The exact mark is in the review form. | Keep the version and mark together in the shared review form. Provide the record’s history before a decision. |
| Wrong turns to watch | A student might confuse a course count with a confirmed place. Staff might inspect a chart before opening the queue. | A student might mistake an available course for an obligation. Staff might mistake a Waiting item for editable work. | Separate eligible and registered counts. Give blocked items an explanatory action. Only ready staff items expose write actions. |
| Recovery | Open a linked course or status view, use the filtered list and clear filters. | Filter by task status or open details directly. | Retain one conflict and confirmation flow. Cross-tab changes are checked on save. |
| Empty records | Classes or offerings still give context. | Staff see an empty task explanation and the worked-example link. | Use Dashboard as the default. Keep task preference optional. |

These are inspected interface properties and potential points of confusion. No participant error rates, preferences, times or usability scores have been collected.

## Measured interaction paths

The optional `tests/design.cjs` script starts with fresh fictional data. Each button activation and each completed field entry counts as one action. Identity switches, selection of the starting view, scrolling and automated assertions are excluded. The separate last-seat path starts with S02 already looking at the full CSE210 offering.

| Task | Dashboard | My tasks | Expected and observed outcome |
|---|---:|---:|---|
| S01 confirms CSE210 | 2 | 2 | Register → Confirm registration. One place is reserved. |
| S02 finds alternatives | 2 | 2 | Details → Eligible courses. The full course drops out. |
| I01 changes 78 to 82 after a return | 4 | 4 | Correct → enter 82 → Review mark → Resubmit mark. Both values appear at review. |
| R01 attempts the old decision and publishes the current one | 5 | 5 | Review → Test outdated decision → Reload version 4 → Publish → Confirm publication. Five accepted events remain. |

The failed v2 decision adds zero events. R01 sees 82 before publication. S01 sees the result only after publication and S02 never receives it in the student view. Scripted counts describe an available route. Actual users may take a different one.

## Changes made during evaluation

| Observed issue | Change | Repeat check |
|---|---|---|
| On a phone, a returned mark could sit below multiple class rows. | Put urgent items first and repeat the feedback in the correction form. | Use I01 in Worked example and open the correction from either starting view. |
| A submitted mark and its earlier correction reason could look like a second outstanding return. | Label historical feedback “Previous return” and show the submission state and version. | Review CSE210 as R01 and expand its history. |
| A combined class and status filter was difficult to express using one row of tabs. | Keep a separate course selector, status tabs, search and sorting in Class lists. | Select CSE210 and Published, search by name, then clear the filters. |
| A transient message disappeared before the next action was clear. | Show a dismissible confirmation linking to the relevant list after a save. | Follow View history after publication and reconcile the five transitions. |
| A summary count moved outside its original scope during refinement. | Calculate the count before assembling dashboard captions. | Repeat dashboard loading and the full workflow for all roles. |

## Navigation and permissions

| Area | Student | Instructor | Registrar |
|---|---|---|---|
| Overview | Dashboard, My tasks | Dashboard, My tasks | Dashboard, My tasks |
| Work | Courses, My registrations, My results | My classes, Class lists, Mark entry, Returned, Submitted | Review queue, Returned, Published, Event history |
| Guidance | Rules & checks | Rules & checks | Rules & checks |
| Phone shortcut | Courses | Marks | Review |
| Search scope | Own pages and course offerings | Assigned classes and their students | Academic records and review pages |

- Select a chart segment or its labelled row to open the matching records. Hover over a segment or focus a legend button for the percentage. Counts remain visible without the chart.
- Press **/** or **Ctrl/Command + K** outside an input to search the portal. Use arrow keys and Enter to open a result. Escape closes the dialog. The search index uses the same selected-user view as the dashboard.
- Course names, identifiers and role-specific statuses are searchable. Registrar Event history also accepts combinations such as **S01 CSE210 v4**. A record arrow opens its full timeline.
- Mobile navigation includes Home, Tasks, the role shortcut and More. On desktop the sidebar can collapse. The compact preference and theme are browser-wide. Task start preferences are per demo identity.
- The chart, task and search views cannot commit a decision directly. The same registration, mark, return and publication forms recheck the latest state before saving.

## Mapping to report scenarios

| Report scope | Phase 3 demonstration | Remaining evidence |
|---|---|---|
| S-01 · term to result | S01 enrols, I01 submits and corrects, R01 reviews, S01 reads 82. R01 traces each transition. | Accounts, term administration, HOD review, calculated grades, GPA and transcript require the wider service. |
| S-02 · peak registration | Two same-origin tabs compete for the last seat. | Independent clients, database transaction testing and peak load. |
| S-03 · result release | The enrolled student sees the published result in the selected view. | Authenticated isolation and release under demand. |
| S-04 · correction | A pre-publication return, reason, revision, outdated decision and publication lock. | Authorised changes after publication with old and new values retained. |
| S-05 · new term | Fixed term and two independent demonstration datasets. | Import, programme configuration and reconciliation. |
| S-06 · server loss | Browser-only session and save-failure handling. | Server backup, recovery time, data loss and database restore checks. |

The [Phase 2 specification](Phase-2.md) retains the business rules and all 40 target requirements. The most relevant links for this comparison are FR-02, FR-10/11, FR-16/17, FR-19–21, FR-24/25 and NFR-09–11. Institutional policy decisions remain open.

## Human review still required

Use a fresh sample for each run. Alternate the order of the two views between participants. Record the first wrong turn, unsupported assumption, help needed, recovery action, time to complete and the person’s own explanation. Leave results blank until observed.

| Reviewer | Prompt | What to record |
|---|---|---|
| Student | “The class is full. What happened to your request, and what can you do next?” | Can they distinguish a full class from a missing prerequisite and find an alternative? |
| Instructor | “Which record needs correction, and why?” | Can they find the reason, compare 78 with 82 and recognise resubmission? |
| Registrar | “Which version is safe to publish?” | Can they recover from a stale decision, release v4 and reconcile five events? |

**Next review** · The design lead records the decision and exceptions. Phase 4 should specify the responsive layouts, field visibility, service boundaries and failure states for the preferred routes. Retain both views until the stakeholder walkthrough resolves any remaining navigation issues.

**Sources** · Group 1 Academic Management Report §§3.1.4, 3.3–3.6, 4.2–4.4 and 7.6, especially Tables 10–11, 16–19 and 31. The role-screen comparison and action counts are Phase 3 project evidence.
