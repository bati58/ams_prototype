ASTU Academic Management System
Group 1 | SEng4303 | Phase 15 development build

Extract the complete ZIP before opening anything. Use fictional records only.

OPTION 1    SINGLE HTML FILE

Double-click AMS-Standalone.html. You only need this file for the offline demo.
Expand Actor accounts below Sign in and click a name to sign in immediately.
Hana Bekele (S01)     Student
Sara Tesfaye (I01)    Instructor
Meron Abebe (R01)     Registrar
Rahel Kebede (A01)    Administrator
Abel Girma (H01)      Head of Department
For manual sign-in, use an ID or email and the initial password AMSdemo7.
Changing it affects manual sign-in in this browser. Shortcuts stay available.
S02 and I02 are also available through the form for practice.
Choose Demo data > My sample for the full academic sidebar in both editions.
Switch between accounts in the same browser and file to share practice records.
Offline accounts use the initial demo password. Use the Python edition for
admin-assigned passwords and recovery links. Offline transcripts and reports
can be printed or saved as PDF using your browser's print dialog.
The default practice term allows direct registration and unassessed drops.
The Registrar can configure deadlines and approvals in Registration rules.
Use the account button at the top right to log out and change accounts.
Sign-in is simulated. Data stays in this browser when local storage is available.

OPTION 2    PYTHON AND SQLITE

On Windows double-click Start_Windows.bat and keep its window open.
Use standard 64-bit Windows Python 3.10 or newer with pip.
The launcher opens the local URL after starting the server.
You can also type python app.py --auto-port --open in this folder.
Expand Actor accounts and click a name to sign in immediately.
The five starter accounts need no typed password or upgrade.

Hana Bekele      Student
Sara Tesfaye     Instructor
Meron Abebe      Registrar
Rahel Kebede     Administrator
Abel Girma       Head of Department

Use the account menu to log out and switch roles.
To register someone, choose Rahel Kebede, then Accounts and Create account.
Assign an email and initial password and give both to the user privately.
New users enter their email and password on the sign-in page.

Anyone using this local service can open all five starter accounts.
Use fictional data and practice passwords only. Records persist in actor-data.
Stop with Ctrl+C. Existing private records stay in the separate data folder.
To open those records with the original password, use this command.
python app.py --data-dir data --auto-port --open

Open Profile or Change password from the top-right account menu.
Use Back to portal to return to your work. Forms open in the main area.
Expand or collapse sidebar groups with the chevrons. The top bar contains
search, refresh, theme and the sidebar toggle.
Use Back or Escape to return to the list.

PHASE 15 NOTIFICATIONS AND SUPPORT

Use the bell beside the theme switch for recent My sample notifications.
Select View all notifications for the Inbox. Sidebar numbers count pending work.
Help & support opens inside the portal. Choose Report a problem, then send
a fictional subject and description. View your request to reply or reopen it.
Sign in as Rahel Kebede (Administrator) to manage requests and send updates.
Use the same browser profile and file when switching offline accounts.

PHASE 14 DEPLOYMENT AND ACCEPTANCE

The Windows launcher keeps its five classroom users. Help and support loads
case summaries by page and opens the selected history. The private Linux
configuration requires separate storage and a console-created administrator.
See docs/Deployment.md and docs/Acceptance.md for the rehearsal and open checks.
Institutional release remains pending.

PHASE 13 IN THE PYTHON EDITION

Stop the previous service with Ctrl+C. Back up actor-data before starting.
Start_Windows.bat upgrades academic databases to schema version 5.
Choose My sample. Follow the steps below to publish a result first.

Student              My transcript > Download PDF
Instructor           Reports for assigned sections
Head of Department   Reports for the department
Registrar            Reports across departments
Administrator        Bell > View all notifications

Select a term and choose Enrolment or Performance for CSV and PDF exports.
Pass rates include failures. Transcripts show released results only.
All five roles can use the bell to read notices and open the full Inbox.
The server sends no external email. The transcript is an unofficial sample.

PHASE 12 IN THE PYTHON EDITION

Use Demo data and choose My sample. With the initial CSE210 class,
1. Student registers for CSE210.
2. Instructor opens Assessments, edits components and chooses Use coursework
   and exam. Save, then enter 32 and 75 under Mark entry. The total is 77.
3. Head of Department opens Result approvals and approves with a note.
4. Registrar opens Review queue and chooses Approve and publish.
5. Student opens My results and My GPA.
6. Instructor can request an amendment from Assessments. The current
   result stays visible until the new version passes both reviews.

The Registrar can edit sample grade bands and repeat rules in Grading policy.
See README.md for grading assumptions, upgrades and the complete walkthrough.

PHASE 11 IN THE PYTHON EDITION

Use Demo data and select My sample. Choose the original sample term.
1. Registrar opens Timetables, adds a room and schedules CSE210.
2. Registrar opens Registration rules, enables department approval and
   sets an add/drop deadline of today or later.
3. Student opens Add / drop, chooses Add courses and requests CSE210.
4. Head of Department opens Registrations and reviews the request.
5. Student reads the note under Add / drop. An approved class appears in
   My timetable. Instructor sees the confirmed student in Class lists.
6. Student can drop before assessment through the deadline.

The original demo uses direct registration. Reset keeps rules and sessions.
The Registrar can turn approval off and clear the deadline under Edit rules.

PHASE 10 IN THE PYTHON EDITION

Use Demo data and select My sample. As Registrar, open Academic setup.
Create a course, term, registration window and section. Assign an instructor
in Offerings, publish the offering and activate the term.
Open Student records to import a CSV using the downloadable template.
Students submit corrections from My student record. The Registrar reviews
them in Corrections. Published results remain available across terms.
See README.md for the complete walkthrough and upgrade instructions.

FIVE-MINUTE DEMONSTRATION WITH THE DEFAULT SINGLE MARK

1. S01 registers for CSE210 under Courses.
2. I01 submits 78 under Mark entry.
3. R01 returns the mark with a reason under Review queue.
4. I01 enters 82 under Returned and resubmits.
5. H01 approves v4 under Result approvals. Optional offline.
6. R01 checks v4, publishes it and opens Event history to see five events.
7. S01 sees 82 under My results.

The Registrar can reset the active sample under Demo data. Export evidence first.
See README.md for tests, backup, recovery, packaging and troubleshooting.
