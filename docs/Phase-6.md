> Historical checkpoint. Use the root README for the current account and launch instructions.

# AMS Phase 6

Open this folder in VS Code. Start the application with Python 3.10 or newer.

    python app.py

Open the printed address. Use Ctrl+C to stop. For a second server choose a separate folder and port.

    python app.py --port 0 --data-dir rehearsal

The server binds to this computer. The identity selector is for fictional classroom demonstrations only. All five identities are selectable, with no authentication. Anyone using this instance can reset a sample. Use separate data directories for each project. No database is shipped. The server creates both databases on first launch. Earlier Phase 5A browser records are left in browser storage and are not imported.

The server checks prior passes, capacity, role, instructor assignment, mark format, return reason, record state and version. A write checks the sample revision as well as the individual record, so an unrelated change can require a refresh. A repeated request retains its ID. The Python transaction updates the event history together with the record. Practice sessions run in memory.

## Try the academic workflow

1. With S01 in My sample, register for CSE210.
2. With I01, enter 78, confirm and submit.
3. With R01, return the mark for correction with a reason.
4. With I01, correct the mark to 82.
5. With R01, try the outdated decision, reload v4 and publish.
6. With S01, check for 82. With S02, verify the result is private.
7. In Worked example, inspect the separate set of eleven historical events.

## Verification

The application uses the Python standard library. The separate browser tests require Playwright and Chromium.

    python -m pip install playwright
    python -m playwright install chromium
    python verify.py

The test suite launches temporary local servers, runs role workflows and checks data after a restart. Existing sample files are not used. The additional JavaScript client tests can run with Node.js 18 or newer.

    node test-client.cjs

Keep the Phase 5A documentation for the design history. This file describes the current runtime. The earlier browser-only build and test commands are historical.

## Evaluation

Open Evaluation from the sidebar or More. Select a role check and record the observation. Moderator notes stay in this browser profile under separate identity and sample keys. Export them as JSON before clearing the browser. Manual observations are separate from automated checks. Treat all entries as fictional data.
