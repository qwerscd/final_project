# Full-Stack Study System

Course project for my thesis (Design and Development of a Full-Stack Study System).
Author: Chen Junshuo

It's a web app for course selection and academic records. Students can choose courses
and check grades, teachers can manage their courses and grade records, and administrators
can manage users, courses, and enrollments.

GitHub: https://github.com/qwerscd/final_project

## What I used

- Vue 3, JavaScript, Element Plus, and ECharts for the web app.
- Python 3.10+ and Flask for the REST API.
- MySQL 8.0+ for persistent data.
- JWT-based sessions for login and role-based access.
- Avatar image files are stored locally in `backend/uploads/avatars/`.

The Flask app creates the configured database, tables, and seed records when it starts.
The MySQL account in `backend/.env` needs permission to create a database and tables.
The schema and initial data are also in `backend/sql/schema.sql`.

## Main functions

Students can register, log in, browse and search courses, view course details, enroll,
drop eligible courses, view their selected courses, and check grades. They can also
update their profile, change their password, and upload a profile photo.

Teachers can view their dashboard, create and edit their own courses, manage course
schedules, see enrolled students, enter or update grades, and review grade change history.

Administrators can view system reports, search and manage user accounts, enable or disable
accounts, reset passwords, create and manage courses, assign teachers, and search or
remove enrollment records.

The role dashboards include ECharts visualizations for course, enrollment, and grade data.

## Rules I implemented

- Each course has a capacity. Enrollment checks available seats in a database transaction
  so concurrent requests cannot exceed that capacity.
- A student can have only one enrollment record for a course. The application reuses that
  record if the student drops and later selects the course again; the database also has a
  unique constraint on the student and course pair.
- Students, teachers, and administrators have separate pages and API permissions.
- Teachers can manage only courses assigned to them.
- A student cannot drop a course after a grade has been recorded.
- Administrators cannot delete a course while it has active enrollments.
- Grade changes are stored in a history table. Administrative account, course, and
  enrollment-management changes are recorded in an operation log.
- Seed accounts use the initial password `123456`. Users can change their own password;
  administrators can reset another account to the initial password.

## How to run

Requirements: Python 3.10+, Node.js 20+, pnpm, and MySQL 8.0+.

Clone the project and start the backend:

macOS / Linux:

```sh
git clone https://github.com/qwerscd/final_project.git
cd final_project/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Windows (PowerShell):

```powershell
git clone https://github.com/qwerscd/final_project.git
cd final_project\backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit the new `.env` file with the local MySQL credentials and a private `SECRET_KEY`, then run:

```sh
python run.py
```

The API listens at `http://localhost:5001/api`. Database creation and schema initialization
happen automatically when the backend starts.

In another terminal, start the web app:

```sh
cd final_project/frontend
pnpm install
pnpm run dev
```

Open `http://localhost:5173`. If that port is already in use, open the alternate URL printed
by Vite. The default API URL is `http://localhost:5001/api`; to change it, set
`VITE_API_BASE_URL` in `frontend/.env.local`.

## Running the tests

Automated tests are not currently included in this repository.

## Test accounts

All seeded accounts use the initial password `123456`.

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `123456` |
| Teacher | `teacher01`, `teacher02`, `demo_teacher03`, `demo_teacher04` | `123456` |
| Student | `student01`, `student02`, `demo_student03`–`demo_student12` | `123456` |

Students can also register from the sign-in page.

## Demo: Seeded courses and grade records

The initial dataset contains 19 courses, 4 teachers, 12 students, 58 enrollment records,
and 44 grade records. It includes active and inactive courses, active and dropped
enrollments, and pending, passing, and failing grades.

Steps for a short walkthrough:

1. Sign in as `demo_student03` and open **My Courses** or **Grades** to view seeded records.
2. Sign in as `teacher01` and open **Courses** to view assigned courses and manage grades
   for enrolled students.
3. Sign in as `admin` and open the dashboard, user management, course management, or
   enrollment management pages.

## Database (14 tables)

- `sys_role` — role codes and names.
- `department` — academic departments.
- `sys_user` — shared account, contact, status, and avatar metadata.
- `student_profile` — student number, major, year, and department.
- `teacher_profile` — teacher number, title, and department.
- `admin_profile` — administrator staff number.
- `course_category` — course categories.
- `course` — course details, capacity, term, status, and teacher assignment.
- `course_schedule` — meeting days, times, and rooms.
- `enrollment` — student course selections and drop status.
- `grade_record` — score, letter grade, and remarks for an enrollment.
- `grade_audit_log` — grade change history.
- `auth_session` — issued and revoked login sessions.
- `operation_log` — administrator and system operation records.

## Folder layout

```text
backend/
  app/
    common/          # Authentication, database, responses, and validation
    routes/          # Auth, profile, course, student, teacher, and admin APIs
    services/        # Grade-related business logic
    config.py
  sql/schema.sql     # Tables and seed data
  requirements.txt
  run.py
frontend/
  public/assets/     # Login page background image
  src/
    api/             # API clients
    components/      # Shared UI components and charts
    layouts/         # Student and staff layouts
    pages/           # Auth, student, teacher, admin, and profile pages
    router/          # Routes and role checks
    stores/          # Authentication state
    styles/
    utils/
  package.json
  pnpm-lock.yaml
```
