# Staywell | Five-minute walkthrough

Use fictional sample data. Read through the implementation and adapt it before presenting. The most useful files to understand first are core/services.py, core/api.py and core/tests.py.

## 1. Start with the housing desk

Sign in as admin@stay.test using the generated sample password. On a fresh database, 16 of 30 beds are occupied, 11 are vacant, two are under maintenance and one is manually reserved. Explain why vacant beds are fewer than total beds minus occupied beds. Select Building C to see its blocked inventory. Go back to Overview and open Expiry alerts.

### Demonstrate Excel import

Open Residents → Import Excel and download the sample with two employees. Choose this file and preview it. Point out the review step and confirm both records. Return to the directory to find Isha Verma and Daniel King. Preview the same workbook again to show duplicate IDs are rejected without overwriting anyone. Check Expiry alerts for their sample documents.

## 2. Match a team and an employee

Open Find a bed and search for **free beds in Building B for 3 people from the same team**. The shared room on floor 2 has four free beds. Explain the difference between a group search and individual assignments.

Go to Residents, locate **Eli Reed** and click Find bed. The first result in Building B has a roommate in the same department and on the same shift. The score is 50 + 30 + (20 − 2.4) = 97.6. Choose an available bed, keep “Check in now” and enter “1 key, desk and chair”. Confirm. In Allocations, show the new stay and inventory. In Overview, occupancy should have risen to 17 of 30.

## 3. Show a transfer

Choose **Maya Patel** in Allocations. She already has several days of history. Use Transfer, keep today's date and select a free bed in **Building A, F2, 202**. Record the returned items and the new inventory. The previous stay is completed and the new stay uses the shared-room rate. The two rows are saved in one transaction.

For an error example, try transferring a different female resident into a vacant bed in Building C. Its male-only policy rejects the transfer and the original assignment remains open.

## 4. Follow a maintenance request

Open Properties and select Room QR for Maya Patel's current room (Building A, F2, 202 if you followed step 3, otherwise Building A, F1, 101). Use Copy link, open it in an incognito window and sign in as resident@stay.test. Show the prefilled location and enter “Reading light needs replacement”. Refresh the staff window and open Maintenance. Assign a technician, start service and close the ticket with a resolution. Refresh the resident window to see the outcome.

## 5. Explain payroll and planning

In Statements select Maya Patel and the current month. Show both rates if her previous stay overlaps this month. Add a small deduction, then print or save the monthly statement as PDF. For a simple proration example, 10 nights in a 30-day month at $900 costs $300. Departure night is excluded.

Return to Overview. Set the first hiring plan to 35 and point out projected shortages. Restore it to 4. Explain that forecast hires are additional to booked residents.

## What to know before the interview

- Read validate_stay and overlaps in core/services.py. Two stays conflict if the old start is before the new end and the old end is after the new start.
- Find the transaction in the endpoint decorator in core/api.py. Trace change_stay from checkout through validation of the new bed. A conflict raises Problem and rolls back the transaction.
- Compare the PostgreSQL constraint in core/migrations/0002_no_overlaps.py with SQLite's immediate transactions. Explain why a frontend-only check can fail when two managers click simultaneously.
- Follow the statement function through the February 2024 leap-year test. The calendar determines the denominator.
- Practice changing the ranking weights and updating the corresponding test expectation. Run the tests again. Be ready to explain the trade-off you chose.
- Describe your actual use of AI assistance honestly. Verify the behavior yourself and follow the assessment's originality and disclosure requirements.
