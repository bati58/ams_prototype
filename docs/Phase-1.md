# Phase 1 · Three roles, one academic record

**Group 1 · Adama Science and Technology University**  
**Phase 1 record** · The [Phase 2 requirements register](Phase-2.md) covers the new Rules & checks page for every role. Stakeholder sign-off remains open.

## What each person needs to do

| Role and task | Sidebar after Dashboard | What the dashboard tells me |
| --- | --- | --- |
| **Student** · I need to know whether I can take a course, whether I got a seat and when my result is available. | Courses · My registrations · My results | Course cards show seats and prerequisites. Select a chart label to filter the course list. Only published results count toward my total. |
| **Instructor** · I need to enter marks for my assigned students, find returned work and see what to correct. | My classes · Class lists · Mark entry · Submitted · Returned | Open a class to see its roster. “To mark” counts first entries. “Returned” counts corrections. The assessment chart opens the corresponding rows. |
| **Registrar** · I need to review the latest submission, explain returns and verify what was released. | Review queue · Returned · Published · Event history | Open pending work, check the version and review the latest events. Select a chart label to inspect the records in that state. |

**Shared controls** · Switch fictional users with **Demo identity**. **Walkthrough** highlights the next step. **Demo data** switches between two independent samples or resets just the active one. On phones, open the menu at the top left.

## Follow S01 through Database Systems

Begin with **My sample** and an empty event history. Reopen **Walkthrough** after each action to jump to the next role. The handoff uses the same CSE210 record throughout.

| Actor and screen | Action | Evidence to check | Blocked alternative |
| --- | --- | --- | --- |
| S01 · Courses | Take the last CSE210 seat. | **v1 Registered** · One row appears in I01’s class list. | S01 cannot register twice. S02 sees Full. S01 needs a prior CSE210 pass for CSE310. S02 already has one. |
| I01 · Mark entry | Enter 78, review and submit. | **v2 Submitted** · R01 sees 78. S01 sees Awaiting publication. | I02 has no access to this class in the interface. A blank mark or 101 cannot be submitted. |
| R01 · Review queue | Return with “Please check the laboratory total.” | **v3 Returned** · I01 sees the reason in Returned. | A blank reason keeps the form open. The student cannot see the reason. |
| I01 · Returned | Correct the mark to 82 and resubmit. | **v4 Submitted** · The queue now shows 82. | The student still cannot see the mark. I01 cannot edit while under review. |
| R01 · Review queue | Select **Test outdated decision · v2**. | **Still v4** · Publication is blocked. Four events remain. | The old decision cannot publish 78 or replace 82. Reload the current record. |
| R01 · Review queue | Inspect v4 and confirm publication. | **v5 Published** · Five accepted events. S01 sees 82 / 100 in My results. | The published mark is locked. S02 cannot see S01’s result in My results. |

## Decisions to record at review

| Reviewer | Proposed choice to evaluate |
| --- | --- |
| Student and instructor representatives | Check whether the difference between eligibility, registration and a prior pass is clear. Try the task once without Walkthrough. |
| Instructor and Registrar | Confirm separate first-entry and correction lists, whole marks from 0 to 100 and a required return reason of up to 300 characters. |
| Registrar and project lead | Confirm who may publish and how an exceptional post-publication correction would be authorized. The demo locks published marks. |
| Developer and tester | In Phase 2, map each accepted and blocked action to the report’s checks, including the later Python and SQLite tests. |

**Scope** · Five fictional identities in one term. Anyone can switch identity. Browser views demonstrate visibility rules without enforcing real access control. Real identities, a database, trusted event history and server-side concurrency checks remain outside this build. Keep the five-role university service in the [separate backlog](Roadmap.md#later-work-for-the-five-role-system).

**Basis** · Group 1 Academic Management Report, sample design and test scenarios. See the [checkpoint register](Roadmap.md#work-one-phase-at-a-time) for the remaining work.
