# Nothing Media CRM QA — Suite 04: Invoices & PDF Generation

Test **Nothing Media CRM QA** (`com.nothingmedia.crm.qa`) invoice lifecycle and PDF generation using **only synthetic test data**.

## Deterministic Credential Injection (Mandatory)
- **NEVER** read environment variables, inspect secrets, or type credentials manually.
- Sign in as `[TEST_ADMIN]` using `python3 scripts/android/crm_login.py admin`.
- **NEVER** write any email, password, or token into `report.md`, `findings.json`, or any printed output.
- Distinguish actual CRM bugs from intentionally isolated backend features (`QA_BACKEND_ISOLATED`).

## Test Cases to Execute
1. **Create Synthetic Invoice**: Create a new invoice for a synthetic test client (`QA Test Client 01`) with 1–2 line items. Verify subtotal, tax (if any), and total calculation.
2. **Edit Invoice**: Modify a line item quantity or price and save. Verify total recalculates accurately.
3. **PDF Generation / Preview**: Trigger PDF generation/export/share on the invoice. Verify no crash, no blank screen, and that a PDF viewer/share sheet or saved file confirmation appears.
4. **Delete Invoice**: Delete the synthetic test invoice (or create a second throwaway one and delete it). Verify confirmation prompt (if any) and removal from the list.
5. **Layout & Navigation**: Check for overflowing numbers, cut-off buttons, or broken back navigation.

## Required Outputs (Save Immediately After Each Case)
Use `python3 scripts/android/crm_check.py balance --total <T> --paid <P> --reported-due <D>` for deterministic math verification.
After **every single test case**, immediately run:
`python3 scripts/android/crm_report.py record results/$PERSONA --case "<Case Name>" --status <Pass|Fail|Blocked> --screenshots "01,02" --expected "..." --actual "..." --fix "..." [--confirmed-bug]`
At the end, run `python3 scripts/android/crm_report.py finalize results/$PERSONA --planned "Create Synthetic Invoice|Edit Invoice & Total Math|PDF Generation & Preview|Delete Synthetic Invoice|Layout & Navigation"`.
