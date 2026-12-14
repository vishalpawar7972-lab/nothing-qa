# Nothing Media CRM QA — Suite 02: Attendance & Admin Attendance Management

Test **Nothing Media CRM QA** (`com.nothingmedia.crm.qa`) attendance workflows using **only synthetic test data**.

## Deterministic Credential Injection (Mandatory)
- **NEVER** read environment variables, inspect secrets, or type credentials manually.
- Use `python3 scripts/android/crm_login.py staff` for `[TEST_STAFF]` and `python3 scripts/android/crm_login.py admin` for `[TEST_ADMIN]`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output.
- Distinguish actual CRM bugs from intentionally isolated backend features (`QA_BACKEND_ISOLATED`).

## Test Cases to Execute
1. **Staff Check-In**: Sign in as `[TEST_STAFF]`, navigate to Attendance, and perform Check-In. Verify timestamp/status updates.
2. **Duplicate Check-In Prevention**: Attempt to Check-In a second time immediately. Verify the app blocks duplicate check-in or disables the button with clear feedback.
3. **Staff Check-Out**: Perform Check-Out and verify duration/status updates accurately.
4. **Admin Attendance Management**: Sign out of Staff, sign in as `[TEST_ADMIN]`, open Attendance Management, and verify `[TEST_STAFF]`'s check-in/out record is visible and manageable (filter/view/edit if supported).
5. **Layout & Crash Check**: Verify no clipped text, unresponsive buttons, or unhandled errors.

## Required Outputs (Save Immediately After Each Case)
After **every single test case**, immediately run:
`python3 scripts/android/crm_report.py record results/$PERSONA --case "<Case Name>" --status <Pass|Fail|Blocked> --screenshots "01,02" --expected "..." --actual "..." --fix "..." [--confirmed-bug]`
At the end, run `python3 scripts/android/crm_report.py finalize results/$PERSONA --planned "Staff Check-In|Duplicate Check-In Prevention|Staff Check-Out|Admin Attendance Management|Layout & Crash Check"`.
