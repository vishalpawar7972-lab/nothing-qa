# Nothing Media CRM — Suite 02: Attendance & Admin Attendance Management

Test **Nothing Media CRM** (`com.nothingmedia.crm`) attendance workflows using **only synthetic test data**.

## Security Rules (Mandatory)
- Read credentials ONLY from `$CRM_STAFF_EMAIL`, `$CRM_STAFF_PASSWORD`, `$CRM_ADMIN_EMAIL`, `$CRM_ADMIN_PASSWORD`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or printed output. Use `[TEST_STAFF]` / `[TEST_ADMIN]`.

## Test Cases to Execute
1. **Staff Check-In**: Sign in as `[TEST_STAFF]`, navigate to Attendance, and perform Check-In. Verify timestamp/status updates.
2. **Duplicate Check-In Prevention**: Attempt to Check-In a second time immediately. Verify the app blocks duplicate check-in or disables the button with clear feedback.
3. **Staff Check-Out**: Perform Check-Out and verify duration/status updates accurately.
4. **Admin Attendance Management**: Sign out of Staff, sign in as `[TEST_ADMIN]`, open Attendance Management, and verify `[TEST_STAFF]`'s check-in/out record is visible and manageable (filter/view/edit if supported).
5. **Layout & Crash Check**: Verify no clipped text, unresponsive buttons, or unhandled errors.

## Required Outputs
- Capture numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN`.
- Write `results/$PERSONA/report.md` (with Pass/Fail/Untested per test case, confirmed bugs vs suspicions, severity, steps, expected vs actual, screenshots, recommended fixes) and `results/$PERSONA/findings.json`.
