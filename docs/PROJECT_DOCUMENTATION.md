# SchoolHub - Project Documentation

Last updated: December 2026.

## 1. Overview

SchoolHub is a multi-tenant school management system. One platform serves many schools. Each school has its own
classes, teachers, students, parents, results, attendance and fees, and cannot see any other school.

Repositories:
- `-schoolhub` (this repo): the backend API (Django REST Framework, PostgreSQL).
- `schoolhub-frontend`: the website (React, TypeScript, Vite, Tailwind CSS).

Current status: live on Render for testing with fake demo data. It is not yet ready for real student data (see section 13).

## 2. Roles

| Role | Who | Can do |
|---|---|---|
| Super Admin | Platform owner | Create and manage schools. Open any school. Django admin site. |
| School admin | Principal or office | Manage their own school: teachers, students, parents, classes, subjects, timetable, fees, invoices, payments. |
| Teacher | Class and subject teachers | Take attendance and enter results only for classes and subjects on their timetable. Log lessons. See their own classes, subjects and students. |
| Parent | Guardian | See attendance, results and fee status of their own children. Receive notifications. |
| Student | Pupil | See their own results and attendance. |

## 3. Architecture


- The website is a single-page app. Render rewrites every address to `index.html`.
- The API is stateless. Login returns a token that expires after 7 days (`TOKEN_LIFETIME_DAYS`).
- WhiteNoise serves the API's static files. Uploaded media files are not durable on Render (see section 13).

## 4. Main data

| Area | Models |
|---|---|
| Accounts | User (with role and school), Notification |
| Schools | School |
| People | Student (linked to a parent user), Teacher |
| Academic structure | AcademicLevel, AcademicSession, Term, Class, Subject, Enrollment (student in a class for a term), TimetableEntry (teacher, class, subject) |
| Assessment | Result (CA, exam, total, grade), Attendance (one record per student per date) |
| Teaching log | SchemeTopic, LessonLog |
| Fees | FeeType, FeeStructure, StudentDiscount, Invoice, InvoiceLineItem, Payment (can be voided) |
| Communication | Announcement, Notification |

Every school-owned record has a `school` link. That link is what keeps schools separate.

## 5. Features

Admin and school admin:
- Dashboard with students, teachers and classes (cards open the Students and Teachers pages).
- Create students, teachers and parents. Link parents to children.
- Classes, subjects, terms and sessions, timetable, announcements.
- Fees: fee types, structures, discounts, invoice generation, recording and voiding payments.

Teacher:
- "My teaching" dashboard with three tabs: My classes, My subjects, My students.
- Class page: everyone starts as Present. Tap exceptions, save. Tags show Saved, Not saved or Changed. A list shows what was recorded for the date.
- Results entry per class and subject (CA out of 40, exam out of 60, total and grade calculated).
- Report cards per class with totals, averages, grades and positions (ties handled).
- Today's lessons: start and end a lesson, log the topic taught.

Parent and student:
- Dashboards with tabs for children, results, attendance and fee status.
- Notification bell (checks every 60 seconds). Parents are told when a child is marked absent or late.

Public:
- Homepage, login, school registration, password reset.

## 6. Security

- **Authentication:** token authentication. Tokens expire after 7 days. Expired tokens are rejected and replaced at the next login.
- **Brute force protection:** django-axes locks an account after repeated wrong passwords. Throttling limits request rates.
- **School isolation:** every query is filtered by the user's school. Automatic tests build two schools and check that A can never read or change B.
- **Role rules inside a school:** teachers can only save results for subjects they teach in that student's class, and attendance only for classes with a timetable slot. Students see only their own records. Parents see only their own children.
- **IDOR protection:** access is checked on the server for every read and write, not just in the website.
- **Transport and settings:** HTTPS in production, secrets only from environment variables, CORS allow list, production hardening block in `settings.py`.
- **API output:** in production the API returns JSON only (no browsable web page).
- **Secrets:** never commit `.env`, database URLs or backups.

## 7. API reference

Base address: `/api/`. Everything except login, registration and password reset needs the header `Authorization: Token <token>`.

### Account

| Address | Method | Purpose |
|---|---|---|
| `/api/login/` | POST | Log in, returns a token |
| `/api/register-school/` | POST | Register a new school and its admin |
| `/api/me/` | GET | The logged-in user |
| `/api/create-student/`, `/api/create-teacher/`, `/api/create-parent/` | POST | Create accounts (admin) |
| `/api/password_reset/`, `/api/password_reset/validate_token/`, `/api/password_reset/confirm/` | POST | Password reset flow |

### Standard resources (list, create, read, update, delete, with role checks)

`schools`, `levels`, `sessions`, `terms`, `classes`, `subjects`, `enrollments`, `results`, `attendance`, `students`,
`teachers`, `announcements`, `timetable`, `feetypes`, `feestructures`, `studentdiscounts`, `invoices`,
`invoicelineitems`, `payments`.

Examples: `GET /api/students/`, `POST /api/results/`, `GET /api/attendance/?class_assigned=4&date=2026-12-01`.

### Fees extras

| Address | Method | Purpose |
|---|---|---|
| `/api/invoices/generate/<enrollment_id>/` | POST | Generate an invoice for an enrollment |
| `/api/payments/<id>/void/` | POST | Void a payment (kept for the record) |

### Class tools

| Address | Method | Purpose |
|---|---|---|
| `/api/classes/<id>/overview/` | GET | Students and subjects of a class |
| `/api/classes/<id>/attendance/` | POST | Save a whole class's attendance for a date (also notifies parents) |
| `/api/classes/<id>/results/` | GET, POST | Read and save scores for a class and subject |
| `/api/classes/<id>/report-cards/` | GET | Report cards with totals, averages, grades and positions |

### Teaching

| Address | Method | Purpose |
|---|---|---|
| `/api/teaching/my-classes/` | GET | The teacher's own classes, subjects and students |
| `/api/teaching/today/` | GET | Today's lessons for the teacher |
| `/api/teaching/start/` | POST | Start a lesson |
| `/api/teaching/<id>/end/` | POST | End a lesson |

### Notifications

| Address | Purpose |
|---|---|
| `/api/notifications/` | List the user's notifications |
| `/api/notifications/<id>/read/` | Mark one as read |
| `/api/notifications/read-all/` | Mark all as read |

Other: `/admin/` is the Django admin site (Super Admin), `/media/` serves uploaded files.

## 8. Local setup

See the README in each repo. Short version: backend on port 8001 with PostgreSQL, frontend on port 5173 with
`VITE_API_URL=http://localhost:8001/api`.

## 9. Environment variables

See the table in the backend README. The website needs only `VITE_API_URL` (build time).

## 10. Deployment on Render

| Service | Type | Notes |
|---|---|---|
| School Hub | Web service | Build `bash build.sh`, start `gunicorn schoolhub_backend.wsgi:application` |
| School Hub db | PostgreSQL | Free plan in Frankfurt |
| School Hub Web | Static site | Build `npm install && npm run build`, publish `dist`, `VITE_API_URL` set to the backend address plus `/api`, rewrite `/*` to `/index.html` |

Deploying: push to `main` on GitHub. Render rebuilds automatically. Push the backend first, then the frontend.

## 11. Operations

- **Backups:** see [BACKUP_AND_RESTORE.md](BACKUP_AND_RESTORE.md). Run `scripts/backup_db.ps1` weekly once real data exists.
- **Free plan limits:** the free web service sleeps after 15 minutes without visitors (first request takes up to a minute). The free database expires 30 days after creation plus a grace period and has no automatic backups. Upgrade before real use.
- **Demo data:** only for the test deployment. Remove it (or use a fresh database) before a real school starts.
- **Restoring a Render backup into normal PostgreSQL** needs the `pg_attver` filter described in the backup guide.

### Email (password reset codes)

- Sent through Brevo SMTP. The values are set in Render as `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`,
  `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL`. `FRONTEND_URL` must be the
  website address, because the reset link uses it.
- **Use port 2525.** Render's free web services block outgoing traffic on ports 25, 465 and 587, so standard SMTP
  hangs and the request times out. Brevo accepts port 2525, which is not blocked.
- If `EMAIL_BACKEND` is not set, the backend only prints emails in the log. That is the safe default for development.
- `EMAIL_TIMEOUT` (default 10 seconds) stops a blocked connection from hanging the request.
- The Brevo SMTP key expires after one year, and after 90 days without use. Make a new key and update
  `EMAIL_HOST_PASSWORD` in Render. Never put the key in code or chat.
- Every account needs a correct email saved before it can reset a password. Emails are unique per account.
- For real schools, send from an address on your own domain instead of a personal Gmail address.
## 12. Testing

Automatic tests cover token expiry, notifications, isolation between two schools, isolation between roles inside a school,
and teacher scope. Run them before every release (see the backend README).

## 13. Known gaps and roadmap

Must do before a real school uses it:
1. Move or upgrade the database (the free one expires).
2. Password reset email: done (Brevo, port 2525). Renew the SMTP key before it expires, and use a sender on your own domain.
3. Durable file storage for school logos (Render's disk is wiped on every deploy).
4. Privacy policy page and a data protection review (Nigeria's NDPA).
5. Paid web service so it does not sleep.
6. Replace the AI-made homepage photos with real, licensed photos.

Planned features:
- Paystack online payments for fees.
- Publish results, so parents are notified only when results are final.
- Notifications for announcements and payments.
- Principal's view of teachers' teaching hours.
- Classes page for admins.
- Spreadsheet import of students and teachers.
- Weekly assignment marks.