# ASTU Academic Management System

**Group 1 · Introduction to Systems Engineering · Phase 15 development build**

Both editions support students, instructors, registrars, administrators and department heads. Use fictional records on one local computer.

## Start here

| Use | Start | Password | Records |
|---|---|---|---|
| Present without installing software | Double-click **AMS-Standalone.html** and expand **Actor accounts** | Click a name or use the initial password `AMSdemo7` with an ID or email | Browser-local if available |
| Try the classroom server | Double-click **Start_Windows.bat** and expand **Actor accounts** | Click a name to sign in immediately | Local SQLite files in `actor-data` |
| Use an account created by the Administrator | Enter its email and password on the same sign-in page | Assigned during registration | Same `actor-data` folder |
| Open your previous password-protected records | Run `python app.py --data-dir data --auto-port --open` | Your original password | Original `data` folder |

The default launcher starts a separate, persistent classroom workspace. There is no setup or Registrar password prompt. Anyone with access to this local service can open all five starter accounts, including the Administrator. Use only fictional information and passwords you do not use elsewhere. New registrations stay outside the one-click list.

| Choose this name | Role | Account |
|---|---|---|
| Hana Bekele | Student | S01 |
| Sara Tesfaye | Instructor | I01 |
| Meron Abebe | Registrar | R01 |
| Rahel Kebede | Administrator | A01 |
| Abel Girma | Head of Department | H01 |

To change roles, log out from the top-right account menu and expand **Actor accounts** below the **Sign in** button. All five names are available in the standalone file. The extra practice IDs S02 and I02 remain available through the sign-in form.

In **AMS-Standalone.html**, use **My sample** to see the same five role menus as the Windows portal. **Demo data → Worked example** deliberately limits the academic menus in both editions. Switch back to **My sample** to see the full set.

| Account | Main pages in My sample |
|---|---|
| Student | Courses, registrations, Add / drop, timetable, student record and corrections, results, GPA, transcript and inbox |
| Instructor | Classes, class lists, timetable, assessments, mark entry, returned and submitted work, reports and inbox |
| Registrar | Academic setup, student records, corrections, registration rules, timetables, grading policy, review, publication, events, reports and inbox |
| Administrator | Accounts and activity log |
| Head of Department | Instructors, offerings, registrations, result approvals, reports and inbox |

All roles have a dashboard, notifications and Help & support. The offline Administrator creates fictional accounts with the initial demo password. **Change password** updates manual sign-in in this browser. Use the Python edition for administrator-assigned passwords and recovery links. For offline transcripts and reports, choose **Print / Save PDF** and select a PDF destination in the browser print dialog.

These editions have separate data. The HTML demo simulates identity and can be inspected or changed by anyone with the file. Use the Python application for server-side role enforcement. Keep the same browser, filename and location during the standalone rehearsal. If browser storage is unavailable, leave the tab open while changing users. Private browsing and file storage policies can clear sample data.

### Refresh and sign out

Refresh the same tab to return to your module and selected sample. AMS reloads saved records. Save unfinished forms before refreshing. A fresh tab opens the sign-in page. On Windows, tabs share the server cookie, so signing in again can end the earlier session.

After 28 minutes without activity, select **Stay signed in** to continue or **Log out** to finish. AMS signs you out after 30 idle minutes. Refreshing the warning does not restart the clock. Use **Log out** before leaving a shared computer.

Restoring a session requires browser tab storage. Standalone also needs access to its saved account directory. If the browser blocks storage, sign in again after refreshing. The tab stores a reference to the account and its version, activity time and navigation state. Windows checks the active server session before reopening a module.

The launcher uses Python 3.10+ and pip, prefers port 8080 and selects another free port if needed. Leave the console open. If no browser opens, copy the printed address into a browser. Stop with Ctrl+C. Manual start from this folder also works on macOS and Linux.

```text
python app.py --auto-port --open
```

The application uses bcrypt 5.0.0. An installed bcrypt library can be used. The first run otherwise installs a bundled wheel into a hidden local runtime folder using pip with network access disabled. Wheels for standard x64 Windows CPython and x86-64 Linux with glibc 2.34 or newer are included. On other platforms use a virtual environment and run `python -m pip install -r requirements.txt` first. Use `python3` where appropriate. No Python packages are required for the standalone demo.

**Password-protected mode.** Only the explicit `--data-dir` option uses the earlier setup flow. In an empty private folder, create a starting password of 8 or more characters, up to 72 UTF-8 bytes. Each of the eight sample accounts starts with that password and a separate salt. Change passwords independently under **My account → Change password**. Five consecutive failed sign-ins lock the account for 15 minutes. Active sessions expire after 30 idle minutes or when the server stops. A password change signs that user out across sessions. Use separate browser profiles for simultaneous sessions.

**Upgrading from 7.1 or Phase 8.** Stop the service and back up the data folder first. Start the current version with a copy using `python app.py --data-dir path-to-copy --auto-port --open`. To enable the three new accounts in your saved records, select **Add staff accounts with R01** below the sign-in form. Enter the existing R01 password and set the starting password for A01, H01 and H02. This preserves the existing account passwords. Keep the old data separate because the new database schema changes on first launch.

**Upgrading from Phases 9–14.** Stop the service with Ctrl+C and back up the existing folder first. The Windows launcher uses `actor-data` by default. Startup upgrades earlier academic databases to schema version 5 and adds the support request lookup table and indexes. Keep the original backup for use with earlier software.

## Manage accounts and departments

All five portals share the sidebar, top bar, search and mobile navigation. The Administrator sidebar lists **Dashboard**, **Accounts** and **Activity log**. The Head of Department sidebar lists **Dashboard**, **Inbox**, **Instructors**, **Course offerings**, **Registrations**, **Result approvals** and **Reports**. Press `/` or `Ctrl+K` to search. On the Administrator dashboard, select a role in the chart to filter the directory. On a department dashboard, select an instructor or course to view its details, or use the seat chart to filter offerings.

| Sign in as | What to try in the Python edition |
|---|---|
| A01 · Administrator | Select **Accounts → Create account**. Enter an ID, full name, unique email, initial password, role and applicable department. Share the email and password privately. The user can sign in immediately and change their password under **My account**. |
| A01 · Administrator | Edit the account, clear **Active account** and save. The account loses its sessions and unused links. Open **Activity log** and select **View** to see who changed it and when. |
| H01 · Head of Department | Inspect the CSE instructor I01 and offerings CSE210 and CSE220. |
| H02 · Head of Department (private mode) | Inspect the IT instructor I02 and offering CSE310. |

**Recovery.** An Administrator selects **Recovery link** beside an active account and copies the link for the account holder. Share it privately. The application sends no email. A link works once, expires in 15 minutes and stops working after another link is issued or the service stops. If the sole Administrator loses access, start a separate rehearsal in an empty folder and preserve the existing files.

**Scope.** Each account has one role. Staff portals have no mark-entry controls. Department heads have read-only access to their department's instructors and current offerings in My sample. They can review registration requests and approve or return submitted results for that department. An instructor who moves departments loses access to earlier assignments outside the new department. Account changes apply across both datasets. Registrars assign instructors to offerings in **Academic setup**.

## Phase 10 walkthrough

Choose **Demo data → My sample** in either edition. When running offline, keep all account changes in one browser profile and use the same file.

1. Sign in as Meron Abebe (Registrar). Under **Academic setup**, review Departments and Programmes. Add a course such as CS401 under CSE with four credits. Leave the prerequisite empty for this rehearsal.
2. Under **Terms & windows**, add a term with its academic year, start and end dates and a registration window that includes today. Registration dates include both days in Addis Ababa. Only one term can be active. You can switch back without deleting results.
3. Add a section in the new term. Under **Offerings**, assign CS401 to that section, choose I01 and set a capacity. Save the draft, publish it, then activate the term. For a new department, an Administrator first assigns an active instructor under **Accounts**.
4. Sign in as Hana Bekele (Student) and register under **Courses**. Sara Tesfaye (Instructor) sees the assigned section under **My classes**. Return to the previous term with **Activate**. Students can still see published marks across terms under **My student record**.
5. As Registrar, open **Student records** to add, edit or import records. Use **Import CSV** to download the template. This example imports the first student and reports an unknown programme on row 3.

```csv
id,name,programme,year,status,phone
ST123,Liya Taye,CSE,2,Active,
ST124,Alem Bekele,UNKNOWN,1,Active,
```

Use UTF-8, one line per student, the exact header, an existing programme code, a numeric study year from 1 through 12 and one of Active, On leave, Suspended, Withdrawn or Graduated. Phone is optional. Import skips duplicate IDs and already saved profiles. A student account initially shows its directory name, matching programme when available, year 1 and Active as sample defaults. Use the same ID for its academic record. Sign-in details remain under Administrator control. Review the ID before linking a new account.

As Student, go to **My student record → Request correction**. Select a field, enter a proposed value and explain the change. As Registrar, open **Corrections**, review the proposed and current values, choose a decision and add a note. Check **Change history** for the original and new values. Use **Refresh records** when working across browsers.

The sample courses start with three illustrative credits. Prerequisite checks use recorded prior passes. This phase does not infer passes from a mark or set a grading policy. The original sample term has open registration until dates are set. New terms require dates. Student status and account activation are separate.

## Add and drop courses

In **My sample**, sign in as a student and open **Add / drop**. Use **Add courses** to select one or more available courses. Confirm the registration or request approval. To release a confirmed seat, choose **Drop → Confirm drop**. A submitted mark locks the registration.

- In **AMS-Standalone.html**, the initial practice term allows direct registration and drops of unassessed courses until the Registrar configures the rules. The portal updates seat counts, credits, class lists and department records after a change.
- In either edition, the **Registrar** sets the deadline in **Registration rules → Edit rules**. A blank deadline disables drops. The course row explains why a drop is locked.

## Phase 11 walkthrough

Start **Start_Windows.bat** and select **Demo data → My sample**. Use the original sample term and an available CSE210 seat for this exercise. Sign out from the top-right account menu between steps, or use **Refresh records** in separate browser profiles.

1. **Meron Abebe · Registrar** opens **Timetables → Add room**. Enter LAB, Computing lab 1 and 32 seats. Choose **Schedule class**, select CSE210 and LAB, then set Monday from 09:00 to 10:00. Try CSE220 in the same room starting at 09:30. The conflict is refused. Starting at 10:00 works. Instructors come from **Academic setup → Offerings**.
2. Under **Registration rules → Edit rules**, turn on department approval and set the add/drop deadline to today or a later day in the term. To try clearance, require it here and then select **Student eligibility → Clearance** for S01. This tab also records previous passes for prerequisites.
3. **Hana Bekele · Student** opens **Add / drop → Add courses**, selects CSE210 and requests approval. The seat is held. The course appears under **Requests and decisions**. A student can cancel the entire pending request.
4. **Abel Girma · Head of Department** opens **Registrations → Review**, chooses a decision, adds a note for Hana and saves. A rejection releases all reserved seats. To try both outcomes, reject first and submit a new request as Hana before approving.
5. **Sara Tesfaye · Instructor** opens **My timetable** to see her teaching sessions. Her class list includes Hana after approval. Hana can see the confirmed session under **My timetable** and read the decision under **Add / drop**.
6. Before mark entry begins, Hana can select **Drop → Confirm drop** while the deadline is open. The seat becomes available again. Changing the deadline to a past day in the original open sample prevents further additions and drops.

### Sample policy

- Each term starts with direct registration and no credit limits, programme restriction, clearance requirement or add/drop deadline. Set a deadline to enable drops. To return to the original demonstration, switch off these optional rules and clear the limits and deadline.
- Additions must be inside the registration window and on or before the add/drop deadline if set. Drops are available from registration opening through the deadline. Dates include the final day in Addis Ababa (UTC+3). Weekly sessions cannot overlap within the term for a room, instructor or student. Adjacent sessions are allowed.
- Use **Add courses** to reach a minimum load in one request. The minimum counts confirmed credits plus the proposed additions. The maximum also counts other pending credits. Dropping cannot reduce the confirmed load below the minimum. A recorded prior pass applies across terms. The application does not infer one from an unconfirmed grade scale.
- Each department in a request reviews its own classes. All must approve before any course in that request appears on a roster. A department needs an active head for new requests. The five-account sample covers CSE. An Administrator can assign staff to other departments. Approval checks eligibility again and respects the date of the original application. Students can cancel a pending request after the deadline.
- These settings are for fictional records pending academic policy approval. Decisions appear inside the portal. Registration is immediate in the Worked example. My sample supports registration requests in both editions.

## Phase 12 walkthrough

Use **Start_Windows.bat → Actor accounts → Demo data → My sample**. The initial term has CSE210 in the CSE department, a matching instructor and department head, and one seat. Use a fresh workspace for this walkthrough. The standalone file offers optional department review of single marks in My sample. The Worked example keeps the original academic workflow.

1. **Hana Bekele · Student** registers for CSE210. If registration approval was enabled in Phase 11, the department head must first approve the registration in **Registrations**.
2. **Sara Tesfaye · Instructor** opens **Assessments → Edit components** for CSE210. Select **Use coursework and exam**, then **Save components**. The example assigns coursework a maximum of 40 and weight of 40%, and the exam a maximum of 100 and weight of 60%. Customize the names, maxima and weights before submitting any mark. Weights must total 100%.
3. In **Mark entry**, Sara enters 32 for coursework and 75 for the exam. The preview shows 77. Review the scores and submit. The first submission locks component definitions for the section.
4. **Abel Girma · Head of Department** opens **Result approvals → Review**. Choose **Return to instructor**, add a note to check the exam and save. Sara opens **Returned**, changes the exam score to 80 and resubmits. The new total is 80.
5. Abel reviews the new version, chooses **Approve for Registrar review**, adds a note and saves. **Meron Abebe · Registrar** opens **Review queue**, checks the scores and department decision, then chooses **Approve and publish** and confirms. Either reviewer can return a submission. Every resubmission requires a new department decision.
6. Hana opens **My results** to inspect the published component scores and **My GPA** for term and cumulative totals. If a different browser profile made a change, use **Refresh records**.
7. To amend this result, Sara opens **Assessments → Published results → Request amendment**, changes coursework to 38, gives the reason and submits. Hana continues to see 80 while the amendment is pending. After both reviewers approve, the mark becomes 86. Meron can open **Published → Details → Assessment history** to compare the releases, submitted scores, reasons, actors and dates.

### Grading and repeats

- The Registrar can save a new version under **Grading policy**. Enter grade thresholds in descending order, ending with zero. Each submission records its scale. A change applies to new submissions. Amendments retain the original release's scale. A publication requires department approval and final Registrar approval on the same submission version.
- A section without configured components uses a single whole mark out of 100. With components, each contribution is the score divided by its maximum and multiplied by its percentage weight. The server rounds the sum once to two decimal places, with halves rounded up, then selects the grade. Published mark details show the scale version.
- GPA is the sum of credits multiplied by grade points, divided by the counted credits. A zero-point failure still counts toward the denominator. A term with no releases has no GPA. Semester GPA uses every released course in that term. For cumulative GPA, the Registrar can choose **All attempts** (default), **Latest attempt** or **Best grade points**. A change to this rule recalculates cumulative GPA without altering released grades. Attempts are ordered by term start, with the original undated sample first and creation order breaking ties.
- These defaults are provisional. Confirm the grading scale, rounding, treatment of repeats and amendment authority with the university before operational use. Recorded prior passes for registration remain separate. Previously released marks are labelled **Imported** and graded under the initial sample scale. Older records cannot supply component scores or decisions that were never stored.

## Phase 13 walkthrough

Use **Start_Windows.bat** and **Demo data → My sample**. The same report pages are available offline with browser-local notifications, CSV reports and browser printing. Continue with a result published in the [Phase 12 walkthrough](#phase-12-walkthrough). To demonstrate a failure, register the student for CSE220 as well, submit 35 under the default grading policy, approve it as department head and publish it as Registrar.

| Sign in as | Open | What to check |
|---|---|---|
| Hana Bekele · Student | **My transcript → Download PDF** | See only your own released marks across terms, including the failure. Compare the credits and cumulative GPA with **My GPA**. |
| Sara Tesfaye · Instructor | **Reports** | Choose the term, then **Enrolment** or **Performance**. Only assigned sections in your department appear. |
| Abel Girma · Department head | **Reports** | Review all published sections in your department. Download a CSV or PDF for the selected term. |
| Meron Abebe · Registrar | **Reports** | Check all departments. With just one pass and one failure, the overall pass rate is 50%. |
| Rahel Kebede · Administrator | **Bell → View all notifications** | Check your personal Inbox for support requests and follow up in **Help & support**. |

- Enrolment counts active registrations per section. A student in two sections counts twice. Pending requests reserve seats separately. A withdrawal frees the seat. Unpublished offerings stay out of reports.
- Released results with positive grade points count as passes. Zero points count as a failure. Overall pass rate divides all passes by all releases. Mean mark includes every release, even a zero. An empty denominator appears as a dash or an empty CSV cell. Pending amendments leave the previous release in place.
- All five roles can reach **Inbox** from the bell. Open it to check registration and correction decisions, result reviews, returns and releases. **Mark as read** changes only your inbox. Use **Refresh** to check again. Use **Help & support** on a support notification to follow up on a request.
- To test reminders, the Registrar can set the active term's add/drop deadline to today under **Registration rules**, within the term's valid dates. Active students get one notice per deadline type and date from three days before the deadline through the final day, using Addis Ababa dates. The server checks once a minute while running and on inbox refresh.
- The transcript is an unofficial sample. The Registrar and ICT still need to confirm the format, pass rule, permitted fields, reporting scopes and retention period. Test messages persist until the sample is reset. Backups contain these messages too.
- The server reads the bundled PDF library and Inter fonts directly. Windows Nyala or a supported Linux Ethiopic font enables Amharic text. Unsupported characters appear as Unicode codes in the PDF. See [PDF dependencies](vendor/README.md).

## Phase 14 deployment and acceptance

- The Windows launcher remains the local five-actor classroom edition. Restart it to load the edited source. Inbox and support requests load a page at a time.
- The [private Linux deployment guide](docs/Deployment.md) covers a separate administrator-only setup, Caddy HTTPS gateway, Waitress process, scheduled snapshots, health checks and escalation. Use fictional test data. Deployment and public release are pending verification.
- The [acceptance record](docs/Acceptance.md) documents measured results, scope, unresolved checks, the proposed field inventory and the five-role rehearsal. Run `python tools/acceptance.py` to summarize review forms.
- The standalone file and archives are generated separately. The private deployment remains subject to institutional review.

## Present the academic workflow

Use a fresh My sample with the default single mark. Department approval is optional in the standalone demo.

1. **Hana Bekele · S01** opens Courses and registers for the last CSE210 place. CSE310 requires a previous pass.
2. **Sara Tesfaye · I01** opens Mark entry, enters 78, reviews it and submits.
3. **Meron Abebe · R01** opens Review queue and returns the submission with “Please check the laboratory total.”
4. **I01** opens Returned, reviews the feedback, corrects the mark to 82 and resubmits.
5. **Abel Girma · H01** opens Result approvals, checks v4 and approves with a note.
6. **R01** reviews the corrected mark on v4 and publishes. Event history should show five accepted changes. The department decision appears in Assessment history when H01 reviewed the submission.
7. **S01** sees 82/100 in My results. In private mode, **Dawit Alemu · S02** sees no result for that record and qualifies for CSE310. **Elias Tadesse · I02** sees only CSE310.

Use the top-right account menu to log out between steps. **Profile** and **Change password** each open on their own in the main content area. Use **Back to portal** to resume an unfinished form or return to the previous list.

Select a sidebar heading with a chevron to show or hide its modules. Scroll between the AMS logo and the ASTU footer to reach more links. Use the top bar to switch themes, refresh records, search or collapse the sidebar. On phones, use **More** or the menu icon to open navigation.

Search, forms and record details open in the same content area. Use **Back** or Escape to return to the previous list. When leaving an unsaved account edit, mark or return reason, choose **Keep editing** or **Discard**.

Help & support keeps the theme and account menu. Use Refresh records to load new data after another browser makes a change. The Worked example is separate from My sample. Only a Registrar can reset the active dataset. Reset replaces registrations, results, support records and operating reviews. In the server edition it clears notices, local test emails, registration requests, submissions, amendment histories and decisions across all terms, reactivates the sample term and retains academic setup, timetables, term rules, clearance, passes, assessment components, grading policies, student profiles and correction history. Passwords stay intact.

## Browser storage and recovery

A persistent banner identifies a temporary standalone session. If browser storage becomes full, free space and use **Retry save** without changing the form. For damaged samples, sign in as the Registrar and use **Export original** before choosing **Reset damaged sample**. A failed read needs a storage permission check and a retry. The portal never resets data automatically after a failed read.

## Concurrent changes

An unrelated support ticket or another student's registration can be saved while you enter a mark. If someone edits the same enrolment first, the portal shows the latest record alongside your unsent mark or return reason. Choose **Review draft** to use the draft on an editable version, then review and confirm it again. For a locked record, copy the draft or choose **Check latest** after the status changes.

Drafts last only in the open form. Closing the tab or signing out clears them. A reset invalidates old forms, even when the replacement records have the same IDs. Separate browser profiles detect the reset when they next refresh or submit. Review the latest sample before confirming a reset.

See the [implementation plan](docs/Implementation-Plan.md) for the checkpoint history and upcoming work.

## Phase 15 notifications and support

- Open the **bell** beside the theme switch for up to five recent notifications from **My sample**. Choose **Mark as read**, **Mark all as read** or **View all notifications** for the full Inbox. Reading a message affects only that account. Open the bell again or refresh records to see new activity.
- Sidebar numbers count work awaiting your action. Instructors see marks and returned work, department heads see pending registrations and approvals, and Registrars see ready submissions and pending corrections. Reading a notification leaves the work count unchanged.
- In **Help & support**, choose **Report a problem**, enter a subject and a description, then send. **My support requests** shows your history. Select **View request** to reply or reopen a resolved request.
- The **Administrator** manages requests for all roles. Open a request, choose **Reply**, **Start working on it** or **Resolve request**, write a message and select **Send update**. The reporter receives a notification. The Administrator can select **Worked example** to check practice requests separately.
- Use fictional details only. In the standalone edition, open the same file in the same browser profile to switch roles and follow a request. Each edition keeps its own records. Only the server schedules deadline reminders and stores local message copies for diagnostics. No external email is sent.
- Existing cases retain their messages. The portal groups earlier intermediate stages under **In progress** and displays closed cases as **Resolved**. Historical staff evidence and operating reviews remain in storage.

## Back up and restore the Python edition

Backups cover the permanent local databases. Stop the server first so all three local databases describe the same point in time. Protect the data and backup folders. They include salted password hashes. Never include them in a submission. Use an unused destination each time.

```text
python maintenance.py backup actor-data backups/rehearsal-01
python maintenance.py plan backups
python maintenance.py restore backups/rehearsal-01 restored-01
python app.py --actors-dir restored-01 --port 0 --open
```

For a password-protected backup, use the private source folder and reopen its restored copy with `--data-dir`. Confirm recovery.json and compare records before using a restored copy. The retention command only recommends copies to keep. A prior two-database backup requires account setup on first launch. Use the upgrade steps above for a copy with existing accounts.

## Repeat verification

Server tests use temporary directories and random test passwords. Use normal Python with assertions enabled. Node.js 20+ is for the JavaScript suites. Browser tests use Playwright. The automated browser checks use Chromium. The portal walkthrough also supports Firefox.

```text
python checks.py
python test_security.py
node --test tests/model.test.cjs tests/rules.test.cjs tests/workspace.test.cjs tests/records.test.cjs tests/contract.test.cjs tests/component-states.test.cjs tests/offline-conflicts.test.cjs
node test-client.cjs
python -m pip install playwright
python -m playwright install chromium firefox
python trial.py
python verify.py
python test_layout.py
python test_conflicts.py
python test_storage.py
python test_sessions.py
python test_offline_staff.py
python test_sidebar.py
python test_migration.py
python test_management.py
python test_actors.py
python test_registry.py
python test_registration.py
python test_assessment.py
python test_reporting.py
python test_support.py
python test_portal.py server
python test_portal.py file
```

An optional `python test_portal.py file --browser firefox` repeats the standalone walkthrough in Firefox. An additional `python test_portal.py isolated` exercise runs the exported file with a network-disabled browser and an in-memory origin. Playwright uses an installed Chromium if available. Set CHROMIUM_PATH to override. See [the report addendum](docs/Phase-7.md) for verification boundaries.

## Edit, rebuild and verify

Edit the source and restart the Python application to see changes. The server renders the current source in memory. The standalone file is a generated copy. Use this command to build a new ZIP and matching standalone file in a new timestamped folder under dist.

```text
python tools/build.py
```

After editing, open the updated HTML in the new output directory. Add any new application files to `tools/release-files.txt`. The builder packs only that list, renders the HTML, writes a manifest of SHA-256 hashes, and checks the ZIP. A separate SHA-256 file accompanies each output. Check an existing ZIP with `python tools/build.py --verify path-to-zip`. Extract into a clean folder and rerun the tests after each release.

Templates index.html, portal.html and management.html are source inputs. Launch with the batch file or standalone HTML. The service listens on loopback HTTP only. It is intended for local demonstration, with one-click practice accounts and no institutional identity provider, remote TLS deployment or approval for real academic data.
