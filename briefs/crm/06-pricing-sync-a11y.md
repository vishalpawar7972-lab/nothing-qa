# Nothing Media CRM — Suite 06: Pricing, Categories, Firebase Sync, UI & Accessibility

Test **Nothing Media CRM** (`com.nothingmedia.crm`) price editing, category management, Firebase synchronization, and overall UI/accessibility using **only synthetic test data**.

## Security Rules (Mandatory)
- Sign in using `$CRM_ADMIN_EMAIL` and `$CRM_ADMIN_PASSWORD`.
- **NEVER** write credentials into `report.md` or `findings.json`.

## Test Cases to Execute
1. **Category Management**: Create or edit a synthetic service category (e.g., `QA Test Category`) and verify it appears in the list.
2. **Price Editing**: Edit a synthetic item/service price and verify it saves and displays the updated price.
3. **Firebase Synchronization (Persistence)**: Force-stop and relaunch the app (`adb shell am force-stop com.nothingmedia.crm` then `monkey` launch — do NOT `pm clear`), and verify the synthetic category/price change synced from Firestore and persists after relaunch.
4. **Navigation & Crash Check**: Visit main tabs/drawers and check `adb logcat -d` for unhandled exceptions or fatal crashes.
5. **Accessibility & Layout**: Check font scaling, touch target sizes, contrast, and bottom nav bar overlap.

## Required Outputs
- Capture numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN`.
- Write `results/$PERSONA/report.md` (Pass/Fail/Untested per test case, confirmed bugs vs suspicions, severity, steps, expected vs actual, screenshots, recommended fixes) and `results/$PERSONA/findings.json`.
