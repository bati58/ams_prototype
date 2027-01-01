# Report addendum for Phase 7.1

This release builds on the 151-file Phase 7 archive with SHA-256 `7ad46b3d475cfb1c44412e952acb2dc69e7f434d81ed2747f7fc5e96423cc4bc`. It retains the one-term, three-role sample described in Group 1 report sections 2.5 and 3.6. The five people represent two students, two instructors and one Registrar.

## Updated operating instructions for section 3.6.3

Extract the release and run Start_Windows.bat. It locates Python, starts a loopback server, opens the browser and shows an error message if startup fails. The console command is `python app.py --auto-port --open`. The plain `python app.py` command prints a link and waits. On first use set an initial password for the five sample accounts. Use the account menu to change password, log out, or select personal display preferences. Review README.txt for the rehearsal. The companion AMS-Standalone.html opens without a server and uses the simulated password listed under Demo account details.

## Changes to the submitted sample

| Area | Implementation and evidence |
|---|---|
| Authentication | security.py maintains independent bcrypt hashes and lockout state in accounts.sqlite3. app.py checks a server session, CSRF header, host and origin on writes. Session cookies use HttpOnly and SameSite Strict on loopback. A changed account ID in a request is refused. The server stores session tokens in memory. |
| Profiles and navigation | web/account.js provides profile, display settings, record refresh and logout. The signed-in actor is retained on reload while the session is active. Roles cannot be changed by the walkthrough, by picking another sample or through query parameters. Practice records remain illustrative. |
| Walkthrough | app.js respects student projections. It avoids assuming that an absent staff version means the wrong result was published. Once the mark is released, S01 can see the correct result without a false reset warning. |
| Shared visual design | The sign-in, academic, Evaluation and Help & support screens have the cap favicon and use the selected theme. The instructor profile shows assigned courses. |
| Support | The case evidence now records release and test reference. Failed verification prevents closure. Activity history remains visible after reopening. R01 alone can reset a shared academic sample. |
| Recovery | maintenance.py backs up and reconciles accounts, sample and worked data. A restored legacy two-file backup prompts for account setup. Moderator observations remain in browser storage. Keep separate JSON exports. |
| Distribution | tools/bundle.py embeds scripts, CSS, font, illustration, notices and icons. tools/build.py uses an explicit source list and a fresh output directory, generates the standalone HTML and ZIP together, then checks file digests. The previous Phase 5A packaging routine has been replaced. |

## Repeatable evidence for sections 4.2 and 7.4.2

- checks.py reconstructs P-01 to P-15 against the authenticated service using disposable data. It covers the catalogue, registration, duplicate and seat protection, prior passes, mark boundaries, assigned roles, withholding, correction, outdated decisions, publication, locking, rollback, restart and restoration.
- trial.py replays the 78-to-82 path, times 100 sequential localhost reads and runs 25 paired seat requests. The times are observations for the computer running the test.
- verify.py checks the real server and browser through separate authenticated browser contexts, then exercises support, recovery and corrupt backup rejection.
- test_security.py checks salted hashes, repeat setup, failed sign-in, session invalidation, role scope, reset control, CSRF protection, lockout and simulated expiry.
- test_portal.py checks setup, sign-in, accounts, the academic path, guide, evaluation, support reports and exports. It accepts server, isolated or file mode.
- test_layout.py visits every primary module for all five sample identities at four widths in both themes. The legacy JavaScript browser scripts in docs/history apply to Phase 5A only. The shared tests under tests and test-client.cjs remain executable.

Historical report results are unchanged. Keep observations from this release separate. The team should record its own participant feedback and demonstration approval. Scope for a future university implementation includes administration, department approval, an institutional identity provider, academic calendars and timetables, configurable assessment and GPA, official transcripts, notifications and workload validation. Policy examples remain independent of stored marks and registration. Neither edition is intended for real student information.
