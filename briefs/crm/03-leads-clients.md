# Nothing Media CRM — Suite 03: Leads & Client Management

Test **Nothing Media CRM** (`com.nothingmedia.crm`) Leads and Client management using **only synthetic test data** (e.g., `"QA Test Lead 01"`, `"qa.lead01@example.com"`, `"+910000000001"`).

## Security Rules (Mandatory)
- Sign in using `$CRM_ADMIN_EMAIL` and `$CRM_ADMIN_PASSWORD`.
- **NEVER** write credentials into `report.md` or `findings.json`.

## Test Cases to Execute
1. **Lead/Client Validation**: Open Create Lead/Client and submit with empty required fields or invalid email/phone. Verify inline validation errors.
2. **Create Synthetic Lead & Client**: Create a synthetic lead (`QA Test Lead 01`) and convert or create a synthetic client (`QA Test Client 01`).
3. **Search, Filter & View Details**: Search for `QA Test` and verify the created record appears and opens cleanly.
4. **Edit Lead/Client**: Update a field (e.g., notes or status) and verify the change persists.
5. **UI, Keyboard & Accessibility**: Check if the keyboard hides Submit/Save buttons or if long names clip.

## Required Outputs
- Capture numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN`.
- Write `results/$PERSONA/report.md` (Pass/Fail/Untested per test case, confirmed bugs vs suspicions, severity, steps, expected vs actual, screenshots, recommended fixes) and `results/$PERSONA/findings.json`.
