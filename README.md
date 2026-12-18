# Staywell | Staff accommodation

Staywell is a housing operations app for admins, accommodation managers and employee residents. It uses Django 5.2, a same-origin REST API, a responsive HTML/CSS/JavaScript client and a relational database. The default launcher uses SQLite. Docker Compose uses PostgreSQL 18. All three decision-support features work locally with explicit rules.

## 🌐 Live Demo

**[Launch Staywell Application](https://staywell-j888.onrender.com)**

## Start on Windows 11

Extract the ZIP into a writable folder. Open that folder in PowerShell. Check that `dir` shows `run.py`. Choose **one** mode. Both prefer port 8740 and keep separate databases. Both need internet for the first dependency download.

### Fastest path with Python 3.11+

```powershell
python run.py
```

If your Python command is the Windows launcher, use `py -3.11 run.py`. The script generates a private .env file, creates a virtual environment, installs dependencies, applies migrations, seeds an empty database and starts Waitress. Keep the terminal open. Open the exact URL printed after startup. If Windows reserves port 8740 or another app is using it, the Python launcher automatically uses a free local port. Stop with Ctrl+C. There is no Node or PowerShell activation step.

### Docker Compose with PostgreSQL 18

Start Docker Desktop in Linux container mode, then run

```powershell
python run.py --docker
```

Wait for both services to be healthy, then open the printed URL. If Docker cannot publish port 8740, set `$env:STAYWELL_PORT = '8765'` in PowerShell and rerun the Docker launcher. This uses the official postgres:18 image and a named volume mounted at /var/lib/postgresql. No host PostgreSQL port is needed. The Django image uses Python 3.11. To inspect or stop the app, use `docker compose logs web` or `docker compose down`. The database volume persists. Run the original launcher again to restart.

### Sign in

On a local installation, all three fictional demo accounts use the random sample password printed by the launcher. You can also find it in the **DEMO_PASSWORD** entry of your local .env file. Choosing a role on the login screen fills the email only.

| Email | Permissions |
| --- | --- |
| admin@stay.test | All manager actions and creation of manager accounts |
| manager@stay.test | Manage properties, employees, stays, hiring plans, charges and service requests |
| resident@stay.test | View Maya Patel's own records, report issues, view and print statements |

Public sign-up always creates a new resident. For a record already entered by staff, a manager can edit it and add portal credentials. The employee ID must be unique. Newly registered residents require a manager to allocate a bed. Only a checked-in resident can create a maintenance ticket.

### Run tests with one command

With Python installed, from the project root

```powershell
python run.py --test
```

In a running Docker stack, to also test PostgreSQL exclusion constraints

```powershell
docker compose exec web python manage.py test
```

Django creates and destroys a separate test database. The suite has 33 tests. The SQLite run skips the PostgreSQL-only test. See [DEMO.md](DEMO.md) for a walkthrough and examples.

## Import residents from Excel

1. Sign in as Admin or Manager. Open **Residents → Import Excel** beside Add resident. Download the **Blank template** or choose **Sample with 2 residents** for a quick demo. Copies are also in the ZIP's `examples` folder.
2. Fill the Residents sheet. Keep the headers in row 1 and add one employee per row. Use text for Employee ID so Excel keeps leading zeroes. Enter Full name, Department, Nationality, Gender, Shift, Contract start and Contract end. Visa expiry and ID expiry are optional. The Instructions sheet is for reference.
3. Choose an `.xlsx` file, then select **Preview workbook**. Check row numbers, employee IDs and names. Rows with errors appear first. Correct the workbook, save it and choose the corrected file again. Every row must pass before you can confirm.
4. Select **Import N residents**. Newly added employees appear in the directory. To give an employee a login, use **Edit**. To allocate a bed, choose **Find bed**.

The app accepts up to 500 data rows and 2 MB per upload. Use the provided column names, Excel dates or YYYY-MM-DD, gender values Female/Male/Other and shifts Day/Night/Rotating. Formulas, macros, duplicate employee IDs (case-insensitive), invalid contracts and unsupported headers are rejected. The importer uses the Residents sheet or the first worksheet when there is no sheet named Residents. It ignores blank rows. The sample has fictional IDs EX-001 and EX-002. Re-importing the same sample is expected to fail.

Preview does not write employee records. The server signs a fingerprint of the file and staff account for 15 minutes. Confirmation checks that signature and validates the same file again, inside a transaction. New employee records are inserted together. No existing records, logins, stays or charges are modified. Uploaded workbooks are processed per request and are not retained by the app.

## Room maintenance QR codes

1. Sign in as Admin or Manager and open **Properties**. Each room has a **Room QR** button. Choose **Download PNG** for the image, **Print** for a labeled sign or **Copy link** for testing.
2. On a fresh database choose **Building A → F1 → 101**. Paste its link into a private browser window and sign in as `resident@stay.test`. On the hosted app, a resident can scan the printed code with their regular phone camera and use their browser.
3. The form opens with the assigned room and bed. Describe the issue and submit. Open Maintenance in the staff window and refresh to see the new request.
4. Try room 102 with the same resident. The app rejects a different room, including a request opened before a transfer. A scan never creates a ticket on its own.

The QR contains the site URL and a room identifier. It contains no credentials or resident data. The backend verifies the authenticated resident's active stay on every submission. Codes stay valid through changes in occupancy while the domain, database and room ID remain stable. Regenerate signs if the URL or room IDs change. A localhost code only works on the computer serving the app. Generate signs on the hosted site before distributing them.

## Deploy the web app on Render

The frontend calls a persistent Django API and PostgreSQL. The included `render.yaml` Blueprint runs the web service with Docker and connects a managed PostgreSQL database. A static Netlify upload alone cannot run this backend.

1. Extract the ZIP. In a **private** GitHub repository put `render.yaml`, `Dockerfile`, `requirements.txt`, `core/` and `frontend/` at the repository root alongside the other project files. Keep the included `.gitignore`. Never push `.env`, `.venv`, or local database files.
2. Sign in to [Render](https://dashboard.render.com/). Choose **New → Blueprint**, connect that repository and select the branch containing `render.yaml`. Review both services and the quoted costs before applying. The file requests free plans, which depend on account eligibility. Free services may sleep and free databases may expire. Check the current limits before relying on them.
3. Render supplies the public hostname, listening port, database host, user, password and name. It generates a Django secret and three different initial sample passwords. The Docker startup command migrates and seeds only an empty installation. The database owner needs permission to create the `btree_gist` extension.
4. Wait for the web service to become healthy and open its **HTTPS** URL. In its Environment settings, reveal the initial passwords privately. Use `ADMIN_PASSWORD` for admin@stay.test, `MANAGER_PASSWORD` for manager@stay.test and `DEMO_PASSWORD` for resident@stay.test. Changing these values later does not reset existing accounts.
5. Generate QR signs from this hosted site. The canonical domain is the Render hostname. The hosted database starts with fictional demo data and is separate from the local SQLite file. Use demo data only. This setup is intended for an assessment, not live employee records.

## Problem and features

An empty bed today can already be reserved for tomorrow. A housing manager needs to check the entire requested stay, the building policy and the other occupants before handing over keys. Staywell connects those decisions to employee contracts, maintenance history and payroll.

- **Admins** create manager accounts and manage housing operations.
- **Managers** set up buildings and rooms, import employees from Excel, check expiring documents, compare eligible beds, record handovers, handle transfers and issue monthly statements.
- **Residents** see their own accommodation and charges, report faults through a room QR code and follow repairs through closure.

## Architecture

```mermaid
flowchart TB
    Users["Admin · Manager · Resident"] --> Client["Browser · HTML, CSS and JavaScript"]
    Client -->|HTTP| Web["Waitress and Django"]
    Web -->|Static assets| Client
    Web --> Auth["Sessions, CSRF and role checks"]
    Auth --> API["REST endpoints · core/api.py"]
    API --> Rules["Allocation, ranking, search, billing and forecasts"]
    API --> Excel["Excel preview and import · openpyxl"]
    API --> QR["Room QR image · Segno"]
    QR -->|Room link| Client
    API --> ORM["Django ORM and transactions"]
    Rules --> ORM
    Excel --> ORM
    ORM -->|Docker or Render| PG[("PostgreSQL")]
    ORM -->|Local Python mode| Local[("SQLite")]
```

**Why this stack?** Django supplies password hashing, sessions, validation, migrations and transactions. Serving the JavaScript client and API together simplifies cookie authentication and avoids a separate frontend build. PostgreSQL can reject overlapping date ranges at the database level. SQLite gives reviewers a lightweight local option. Each installation uses one database.

## Entity relationship diagram

```mermaid
erDiagram
    AUTH_USER o|--o| RESIDENT : "has profile"
    BUILDING ||--o{ FLOOR : contains
    FLOOR ||--o{ ROOM : contains
    ROOM ||--o{ BED : contains
    BED ||--o{ STAY : hosts
    RESIDENT ||--o{ STAY : occupies
    RESIDENT ||--o{ TICKET : reports
    ROOM ||--o{ TICKET : concerns
    RESIDENT ||--o{ DEDUCTION : incurs

    AUTH_USER {
        int id PK
        string username UK
        string password
        boolean is_staff
        boolean is_superuser
    }
    BUILDING {
        int id PK
        string name UK
        string policy
        decimal distance
    }
    FLOOR {
        int id PK
        int building_id FK
        int number
    }
    ROOM {
        int id PK
        int floor_id FK
        string number
        string kind
        string policy
        string amenities
        string status
        decimal rent
    }
    BED {
        int id PK
        int room_id FK
        string label
        string status
    }
    RESIDENT {
        int id PK
        int user_id FK, UK
        string employee UK
        string name
        string department
        string nationality
        string gender
        string shift
        date start
        date end
        date visa
        date identity
    }
    STAY {
        int id PK
        int resident_id FK
        int bed_id FK
        date start
        date end
        decimal rate
        string state
        string issued
        string returned
    }
    TICKET {
        int id PK
        int room_id FK
        int resident_id FK
        string issue
        date opened
        string technician
        string state
        string resolution
        date closed
    }
    DEDUCTION {
        int id PK
        int resident_id FK
        date month
        string description
        decimal amount
    }
    HIRING {
        int id PK
        date month UK
        int count
    }
```

The diagram shows business entities and selected Django account fields. PK means primary key, FK means foreign key and UK means unique key. A resident can be imported before receiving an account. Each stay preserves the rate and dates for one bed assignment. Tickets retain the original room after a transfer. Hiring plans represent future headcounts, so they have no resident foreign key. The implementation also uses an internal WriteLock row to serialize changes.


## Project structure

| File | Responsibility |
| --- | --- |
| frontend/index.html, style.css, app.js | Browser shell, responsive layout, role-specific views, forms, fetch and error handling |
| core/urls.py, api.py | REST routing, session and role checks, request parsing, form validation and transaction boundaries |
| core/resident_import.py | Workbook templates, parsing, preview validation and atomic import |
| core/services.py | Overlaps, housing policies, pricing, vacancy filters, ranking and forecasting |
| core/models.py, migrations/ | Tables, indexes, foreign keys, date checks and PostgreSQL exclusions |
| core/management/commands/seed.py | Creates fictional staff, buildings, rooms, stays, tickets, plans and charges relative to today |
| core/tests.py | API, service and database tests |
| run.py, server.py, compose.yaml, Dockerfile | Bootstrap, local HTTP service and container deployment |

A building has floors, each floor has rooms, and each room has individual beds. Room capacity is its count of beds. A resident links to at most one Django account. Stay joins a resident to a bed and snapshots the monthly rate. Tickets keep their original room even after a move. Deductions reference a resident and calendar month. Hiring stores a headcount per future month.

### Rules and assumptions

- All dates use the configured local business day, UTC by default. A stay includes arrival and excludes departure. It must cover at least one night, within the contract. The contract end is the last permitted checkout date. This lets a departure and new arrival share a calendar day.
- A reservation blocks its date range. Active check-ins must cover today. Check-ins can record a prior arrival. Actual checkout cannot be in the future. Staff must close overdue stays before another resident can check into the same bed. Cancel unused reservations explicitly. Overdue departures stay visible on the dashboard.
- A transfer closes the old stay and creates a new occupied stay through the original departure date. Both inventory notes are required. An error rolls back both writes. A transfer needs at least one night on the old bed and time left in the stay.
- Building policies restrict eligible genders. A room may restrict them further. “Same” requires each overlapping roommate to share the applicant's gender. “Any” still respects building policy. Manual Reserved and Under Maintenance statuses block all dates until released. Move or cancel existing assignments before blocking. Bed status is derived from service blocks, reservations covering today, and open check-ins. “In service” is the room's service status. Its beds show actual usage.
- Write transactions serialize housing changes with a single row lock on PostgreSQL and immediate write transactions on SQLite. This keeps concurrent policy checks simple at small scale. PostgreSQL also uses btree_gist exclusion constraints on both bed and resident date ranges. The bundled database owner can create that extension. At higher scale, lock affected rooms and resident rows in a consistent order.
- Occupancy is checked-in beds divided by all physical beds, including blocked beds. Vacant counts only available beds. Open requests include all stages except Closed. The departure list covers the next 14 days and any overdue stays.
- Amounts are USD. A monthly statement is calculated live from completed and occupied stays, including planned remaining nights. Reservations are excluded. For each stay, multiply the stored rate by its nights within the month and divide by calendar days in that month. Round half up to cents per line. An early checkout updates the result. Manual deductions are extra positive payroll charges. No payment processing or ledger finalization is included.
- Technicians are names assigned by staff. Managers record progress and a resolution on their behalf. Visa and ID alerts appear at expiry or within 30 days. Residents see only their own alerts.

### Local decision support

1. **Bed ranking** filters out conflicts, blocks and incompatible policies, then awards 50 points for any overlapping roommate in the same department, 30 for a matching shift and up to 20 for proximity (20 minus kilometres, minimum zero). One shared worksite is assumed. All beds in a room share a score. The UI shows the best room first and explains matches.
2. **English search** recognizes full building names, room types, gender terms and counts such as “3 people” or “three beds”. Try “free beds in Building B for 3 people from the same team”. A group requires enough beds together in one room. Each assignment is confirmed separately. The team phrase means co-location. A selected employee supplies department, shift and gender. Query terms override matching dropdowns, but the employee's gender takes precedence. Use date fields for dates. This is a limited grammar, so check the displayed filters.
3. **Forecast** examines the last night of each of the next three months. Confirmed stays and reservations stop at the earlier of departure or contract end. Cumulative new hires are added from their arrival month and assumed to stay through the horizon. Plans represent additional people who do not yet have bookings. Adjust them when booking those employees. Projected occupancy is capped by current serviceable capacity. Excess demand is shown separately. Static blocks are assumed to persist.

### HTTP interface

All paths below start with /api/. The browser uses a Django session cookie and supplies the csrftoken cookie as the X-CSRFToken header for JSON and multipart POSTs. Load / to obtain the CSRF cookie. A successful mutation refreshes the current view. GET state returns only the current role's records. No password hashes are returned.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | state | Current user and role-scoped workspace |
| POST | signup, login, logout, managers | Account operations |
| POST | residents, residents/{id} | Create or update employee details |
| GET | residents/template | Download the blank Excel workbook. Add ?sample=1 for two fictional employees. |
| POST | residents/import/preview | Multipart file field. Returns row results and a signed preview token for a valid file. |
| POST | residents/import | Multipart file and token fields. Revalidate and insert new records. |
| POST | buildings, rooms | Create property records, including floor and beds |
| GET | rooms/{id}/qr | Staff only. Generate the room link, location and QR PNG data URI |
| POST | rooms/{id}/status, beds/{id}/status | Release or block inventory |
| GET | vacancies | Required start, end plus optional resident, building, kind, gender, count, q |
| POST | stays | resident, bed, start, end, action (reserve or checkin), issued on check-in |
| POST | stays/{id} | checkin, cancel, transfer or checkout in the action field |
| POST | tickets, tickets/{id} | Report, assign, update and close work orders |
| GET | statement | month in YYYY-MM and resident ID for staff |
| POST | deductions, hiring | Record an extra charge or update a month’s hiring plan |

Successful reads and updates return 200, creates return 201. Errors use a consistent JSON envelope, for example `{"error":{"status":409,"message":"Bed already allocated for these dates."}}`. Common codes include 400 for invalid fields, 401 for missing authentication, 403 for role or CSRF failures, 404 for missing records, 405 for wrong methods, 409 for conflicts and 415 for wrong body format.

### Configuration and limits

See .env.example for all application settings. The launcher generates SECRET_KEY, POSTGRES_PASSWORD and DEMO_PASSWORD. ALLOWED_HOSTS and TIME_ZONE set local hosts and business time. DB_HOST is blank locally and set by Compose. Keep .env private and persistent. Changing a password variable does not reset an existing account or database. The sample command skips nonempty installations.

This is a local assessment build. It includes hashed passwords, session cookies, CSRF protection and server-side authorization. Before public deployment, remove demo accounts, verify employee identities, add HTTPS and secure cookies, rate limits, audit trails, pagination and backups. No paid services, external AI or personal employee data are needed. Optional features included are a responsive resident portal and document expiry alerts. Room QR signs and Excel bulk import are included.

If the browser cannot connect, wait for the launcher to finish and check the actual port in the printed URL. Stop the other mode before switching. If Docker image downloads fail, use the Python option. If pip cannot connect, check the machine's internet and certificate configuration. Run commands from the extracted folder, never from inside the ZIP. Do not commit .env, the virtual environment or the local database.
