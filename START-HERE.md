# RollCall 1.1 • Faculty pilot

## Upgrading from RollCall V1

Close the old app with Ctrl+C. Make a secure backup of the existing private folder. Extract this ZIP into the existing RollCall folder containing server.py and allow replacement of the application files. This package contains no private folder or virtual environment. Keep those folders intact. Do not run the old and new servers together. Start-Windows.cmd reuses the existing environment. If you extracted to a separate folder, copy the previous private folder into the new folder beside server.py before launching.

Open a new session for testing. Previously finalized sessions and manual decisions are preserved. No re-enrollment is needed for existing RollCall SFace templates.

## Run on Windows

1. Extract everything to a writable private location such as a folder under your own user profile. Do not run from inside the ZIP or a shared cloud folder.
2. Install 64-bit Python 3.12 or 3.11 with the Python launcher. Double-click Start-Windows.cmd. Allow internet access for Python dependency installation the first time. The compiled dashboard and all three model weights are included. No Node, MongoDB, GPU or cloud account is required to run the app.
3. Keep the terminal open. Your browser should open a private local faculty link. If it does not, copy the complete link printed by the terminal into Chrome or Edge on this laptop. Do not share it. Allow camera access only when you want to use it.
4. Exit by pressing Ctrl+C in the terminal. Relaunch with the same command file to reopen your register. Each launch creates a new faculty access key and local port.

If the launcher fails, open PowerShell in the extracted folder and use the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

If you use Python 3.11, replace -3.12 with -3.11. If a native module reports a missing DLL, check your x64 Microsoft Visual C++ runtime installation. On Linux or macOS use a virtual environment with the same requirements and run python server.py.

## A first session

1. Open Students and add names, unique roll numbers and a consistent class such as CSE 3A. Names and class labels are case sensitive. Archived students retain their roll number and past records.
2. Face enrollment is optional. Check each volunteer's identity in person, obtain permission, choose Enroll face, start the webcam and capture one clear front-facing image. Only the template is retained. The old project's ArcFace templates are incompatible with SFace. Use manual attendance if consent is declined.
3. Select New session, class and subject. The roster is copied when the lecture starts. Only one lecture can be open at a time. New students appear in future sessions.
4. Start camera. Balanced limits the detector width to 768, More detail to 1152. The preview is independent of the AI sample rate. Choose Continuous or a 15 or 30 second scan. The timer stops scanning, leaving the session open for review. No template is required for manual attendance.
5. When the webcam opens, each Unseen row becomes Absent with a temporary Not seen yet label. Repeated matches that pass quality and liveness checks change the row to Present. The camera does not undo existing manual decisions. Restarting the camera keeps Present students marked. If a student has no face enrollment or the camera cannot verify a face, check manually. A missed detection is not proof of absence. Stop the camera before finalizing and correct any mistakes with the dropdown. CCTV retains its original review flow.
6. Finalize session unlocks CSV, Excel and PDF download. Sessions lets you reopen a register and correct it with a reason. Reports computes percentages by subject from finalized records. Late counts as present and Excused is excluded. Keep subject spelling consistent. PDF is a compact Latin-font summary and clips long fields. Excel and CSV preserve full names and notes.

## Optional IP camera

Set ROLLCALL_RTSP in the launching process to an authorized RTSP URL, then run server.py from the same environment. The CCTV choice appears beside Webcam. One feed is supported. Use a read-only camera account on a trusted network. Do not commit credentials or share the terminal output. The native video library may log connection errors. Closing a feed stops polling and the server releases it after a short idle period. Enrollment uses the webcam. Actual camera compatibility and reconnect behavior require testing at your site.

## Privacy and limits

This is a single-user pilot on a trusted laptop. The local access link grants the full faculty role. There is no student login, multi-user authentication, or tamper-proof audit log. Keep the machine locked when unattended. Do not expose this server to a network. The SQLite database at private/register.sqlite3 contains student names, attendance, correction reasons, enrollment timestamps and sensitive face vectors. It is not encrypted by this app. Protect the folder and exported files, use device encryption and follow institutional approval, consent, retention and deletion procedures. Back up the private folder securely with the app stopped. Erase face removes the active template, not copies in backups. Archive keeps historical marks.

The camera preview and AI samples stay on the laptop for webcam use. No camera images are intentionally saved by the app. Use only authorized volunteers for evaluation. The liveness check is experimental and a photo, replay or look-alike could be misclassified. A Review flag can remain after a later uncertain frame. Verify directly before accepting. This system is unsuitable for unattended decisions, discipline or access control.

## Development

- server.py runs FastAPI and SQLite. camera.py reads a single latest RTSP image. vision.py contains the face-only detector, recognition, passive check and temporal consistency logic. Browser source is React and TypeScript under web. dist contains the prebuilt UI.
- To rebuild, use Node 22+ with npm ci, npx tsc and npm run build. To test, install pytest and httpx in the Python environment and run python -m pytest -q. The test database is temporary.
- See EVALUATION.md for the benchmark procedure and SOURCES.md for model credits.
