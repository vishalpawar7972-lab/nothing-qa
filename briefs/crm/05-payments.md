# Nothing Media CRM QA — Suite 05: Partial Payments & Balance Calculations

Test **Nothing Media CRM QA** (`com.nothingmedia.crm.qa`) partial payments and outstanding balance math using **only synthetic test data**.

## Deterministic Credential Injection (Mandatory)
- **NEVER** read environment variables, inspect secrets, or type credentials manually.
- Sign in as `[TEST_ADMIN]` using `python3 scripts/android/crm_login.py admin`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output.
- Distinguish actual CRM bugs from intentionally isolated backend features (`QA_BACKEND_ISOLATED`).

## Test Cases to Execute
1. **Create Invoice for Payment Test**: Use or create a synthetic invoice (e.g., total `1000`).
2. **Record Partial Payment**: Record a partial payment (e.g., `400`). Verify status updates (e.g., `Partially Paid`), paid amount = `400`, and outstanding balance = `600`.
3. **Overpayment / Invalid Amount Validation**: Attempt to record a payment larger than the outstanding balance (e.g., `99999`) or `0` / negative. Verify validation prevents invalid balance math.
4. **Complete Remaining Payment**: Record the remaining `600`. Verify outstanding balance = `0` and status updates to `Paid`.
5. **UI & Precision Check**: Verify currency formatting, rounding, and no clipped numbers.

## Required Outputs (Save Immediately After Each Case)
Use `python3 scripts/android/crm_check.py balance` and `python3 scripts/android/crm_check.py overpayment` for deterministic math/validation checks.
After **every single test case**, immediately run:
`python3 scripts/android/crm_report.py record results/$PERSONA --case "<Case Name>" --status <Pass|Fail|Blocked> --screenshots "01,02" --expected "..." --actual "..." --fix "..." [--confirmed-bug]`
At the end, run `python3 scripts/android/crm_report.py finalize results/$PERSONA --planned "Create Payment Test Invoice|Record Partial Payment|Overpayment & Zero Validation|Complete Remaining Payment|UI & Precision Check"`.
