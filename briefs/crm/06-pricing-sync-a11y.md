# Nothing Media CRM QA — Suite 06: Pricing, Categories, Firebase Sync, UI & Accessibility

Test **Nothing Media CRM QA** (`com.nothingmedia.crm.qa`) price editing, category management, Firebase synchronization, and overall UI/accessibility using **only synthetic test data**.

## Deterministic Credential Injection (Mandatory)
- **NEVER** read environment variables, inspect secrets, or type credentials manually.
- Sign in as `[TEST_ADMIN]` using `python3 scripts/android/crm_login.py admin`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output.
- Distinguish actual CRM bugs from intentionally isolated backend features (`QA_BACKEND_ISOLATED`).
- For relaunch persistence, use package `com.nothingmedia.crm.qa` (`adb shell am force-stop com.nothingmedia.crm.qa`).

## Test Cases to Execute
1. **Category Management**: Create or edit a synthetic service category (e.g., `QA Test Category`) and verify it appears in the list.
2. **Price Editing**: Edit a synthetic item/service price and verify it saves and displays the updated price.
3. **Firebase Synchronization (Persistence)**: Force-stop and relaunch the app (`adb shell am force-stop com.nothingmedia.crm` then `monkey` launch — do NOT `pm clear`), and verify the synthetic category/price change synced from Firestore and persists after relaunch.
4. **Navigation & Crash Check**: Visit main tabs/drawers and check `adb logcat -d` for unhandled exceptions or fatal crashes.
5. **Accessibility & Layout**: Check font scaling, touch target sizes, contrast, and bottom nav bar overlap.

## Required Outputs (Save Immediately After Each Case)
After **every single test case**, immediately run:
`python3 scripts/android/crm_report.py record results/$PERSONA --case "<Case Name>" --status <Pass|Fail|Blocked> --screenshots "01,02" --expected "..." --actual "..." --fix "..." [--confirmed-bug]`
At the end, run `python3 scripts/android/crm_report.py finalize results/$PERSONA --planned "Category Management|Price Editing|Firebase Sync Persistence|Navigation & Crash Check|Accessibility & Layout"`.
