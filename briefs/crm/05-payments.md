# Nothing Media CRM — Suite 05: Partial Payments & Balance Calculations

Test **Nothing Media CRM** (`com.nothingmedia.crm`) partial payments and outstanding balance math using **only synthetic test data**.

## Security Rules (Mandatory)
- Sign in using `$CRM_ADMIN_EMAIL` and `$CRM_ADMIN_PASSWORD`.
- **NEVER** write credentials into `report.md` or `findings.json`.

## Test Cases to Execute
1. **Create Invoice for Payment Test**: Use or create a synthetic invoice (e.g., total `1000`).
2. **Record Partial Payment**: Record a partial payment (e.g., `400`). Verify status updates (e.g., `Partially Paid`), paid amount = `400`, and outstanding balance = `600`.
3. **Overpayment / Invalid Amount Validation**: Attempt to record a payment larger than the outstanding balance (e.g., `99999`) or `0` / negative. Verify validation prevents invalid balance math.
4. **Complete Remaining Payment**: Record the remaining `600`. Verify outstanding balance = `0` and status updates to `Paid`.
5. **UI & Precision Check**: Verify currency formatting, rounding, and no clipped numbers.

## Required Outputs
- Capture numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN`.
- Write `results/$PERSONA/report.md` (Pass/Fail/Untested per test case, confirmed bugs vs suspicions, severity, steps, expected vs actual, screenshots, recommended fixes) and `results/$PERSONA/findings.json`.
