# Nothing Media CRM — Suite 01: Authentication & Role-Based Access Control (RBAC)

Test **Nothing Media CRM** (`com.nothingmedia.crm`) like a real user on Android. Use **only synthetic test data**.

## Security Rules (Mandatory)
- Read credentials ONLY from environment variables: `$CRM_ADMIN_EMAIL`, `$CRM_ADMIN_PASSWORD`, `$CRM_STAFF_EMAIL`, `$CRM_STAFF_PASSWORD`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output. Refer to accounts only as `[TEST_ADMIN]` and `[TEST_STAFF]`.

## Test Cases to Execute
1. **Invalid Login Validation**: Attempt login with an invalid email format and a wrong password. Verify clear validation/error feedback and no crash.
2. **Staff Login & RBAC**: Sign in as `[TEST_STAFF]`. Verify Staff home/tabs load. Check that Admin-only controls (e.g., pricing/category editing, admin attendance management, invoice deletion) are hidden or blocked.
3. **Logout & Session Clear**: Log out of `[TEST_STAFF]` and verify returning to the login screen with no stale Staff data visible.
4. **Admin Login & RBAC**: Sign in as `[TEST_ADMIN]`. Verify Admin-only navigation/controls are accessible.
5. **Navigation, Layout & Accessibility**: Check for clipped text, overlapping buttons, keyboard covering inputs, or missing labels.

## Required Outputs
- Take numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN` at every key state.
- Write `results/$PERSONA/report.md` listing each test case (`Pass` / `Fail` / `Untested`), confirmed bugs vs AI suspicions, severity (`blocker` / `major` / `minor` / `cosmetic`), reproduction steps, expected vs actual behaviour, screenshot numbers, and recommended fixes.
- Write `results/$PERSONA/findings.json` with `{"score": <1-10>, "issues": [...]}`.
