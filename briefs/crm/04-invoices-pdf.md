# Nothing Media CRM — Suite 04: Invoices & PDF Generation

Test **Nothing Media CRM** (`com.nothingmedia.crm`) invoice lifecycle and PDF generation using **only synthetic test data**.

## Security Rules (Mandatory)
- Sign in using `$CRM_ADMIN_EMAIL` and `$CRM_ADMIN_PASSWORD`.
- **NEVER** write credentials into `report.md` or `findings.json`.

## Test Cases to Execute
1. **Create Synthetic Invoice**: Create a new invoice for a synthetic test client (`QA Test Client 01`) with 1–2 line items. Verify subtotal, tax (if any), and total calculation.
2. **Edit Invoice**: Modify a line item quantity or price and save. Verify total recalculates accurately.
3. **PDF Generation / Preview**: Trigger PDF generation/export/share on the invoice. Verify no crash, no blank screen, and that a PDF viewer/share sheet or saved file confirmation appears.
4. **Delete Invoice**: Delete the synthetic test invoice (or create a second throwaway one and delete it). Verify confirmation prompt (if any) and removal from the list.
5. **Layout & Navigation**: Check for overflowing numbers, cut-off buttons, or broken back navigation.

## Required Outputs
- Capture numbered screenshots with `python3 scripts/android/screen.py results/$PERSONA NN`.
- Write `results/$PERSONA/report.md` (Pass/Fail/Untested per test case, confirmed bugs vs suspicions, severity, steps, expected vs actual, screenshots, recommended fixes) and `results/$PERSONA/findings.json`.
