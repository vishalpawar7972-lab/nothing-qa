# Nothing Media CRM QA — Suite 01: Authentication & Role-Based Access Control (RBAC)

Test **Nothing Media CRM QA** (`com.nothingmedia.crm.qa`) on Android. Use **only synthetic test data**.

## Deterministic Credential Injection (Mandatory)
- **NEVER** read environment variables, inspect secrets, or type credentials manually.
- Use the helper script to submit login forms deterministically without exposing credentials:
  - `python3 scripts/android/crm_login.py invalid` (submits invalid test credentials)
  - `python3 scripts/android/crm_login.py staff` (signs in as `[TEST_STAFF]`)
  - `python3 scripts/android/crm_login.py admin` (signs in as `[TEST_ADMIN]`)
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output. Refer to accounts only as `[TEST_ADMIN]` and `[TEST_STAFF]`.
- Note: Features requiring the separate backend API (`sync_session_claims`, Social Automation, Google Drive, AI Assistant, Push Notifications) are intentionally isolated (`QA_BACKEND_ISOLATED`) and must be distinguished from actual CRM bugs.

## Test Cases to Execute
1. **QA Indicator & Login Screen**: Verify the `QA TEST BUILD • nothing-media-crm-qa` banner and Login screen UI/layout.
2. **Invalid Login Validation**: Run `python3 scripts/android/crm_login.py invalid`, take a screenshot, and verify clear validation/error feedback and no crash.
3. **Staff Login & RBAC**: Run `python3 scripts/android/crm_login.py staff`, take screenshots of Staff screens/tabs, and verify Staff cannot access Admin-only features (pricing/category editing, admin attendance management, invoice deletion).
4. **Session Persistence (Staff)**: Force-stop and relaunch the app (`adb shell am force-stop com.nothingmedia.crm.qa` then `adb shell monkey -p com.nothingmedia.crm.qa -c android.intent.category.LAUNCHER 1`), and verify the Staff session persists.
5. **Logout**: Log out of `[TEST_STAFF]` and verify returning to the login screen with no stale Staff data visible.
6. **Admin Login & RBAC**: Run `python3 scripts/android/crm_login.py admin`, take screenshots, and verify Admin-only navigation/controls are accessible.
7. **Navigation, Layout & Accessibility**: Check for clipped text, overlapping buttons, keyboard overlap, or crashes.

## Required Outputs
- Take numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN` at every key state.
- Write `results/$PERSONA/report.md` listing each test case (`Pass` / `Fail` / `Untested`), confirmed bugs vs AI suspicions, severity (`blocker` / `major` / `minor` / `cosmetic`), reproduction steps, expected vs actual behaviour, screenshot numbers, and recommended fixes.
- Write `results/$PERSONA/findings.json` with `{"score": <1-10>, "issues": [...]}`.
