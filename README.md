# CivicFix – Community Complaint Management System

**CivicFix** is a web-based Community Complaint Management System designed to simplify how residents report and track issues related to government departments and housing societies.

The platform connects residents, administrators, and officers through a centralized system that improves complaint tracking, assignment, communication, and resolution.

## Live Demo

**Website:** https://civic-fix-gray.vercel.app/

## Features

### User Authentication
- User registration and login.
- Secure authentication using JWT.
- Role-based access to dashboards.

### Resident
- Submit community complaints.
- Track complaint status and history.
- View complaint updates and notifications.
- Confirm complaint resolution.
- Reopen complaints when necessary.
- Submit feedback.

### Administrator
- View complaint statistics and dashboard.
- Manage complaints.
- Assign complaints to officers.
- Manage departments and organization members.
- Monitor complaint progress and audit logs.
- Configure escalation rules.

### Officer
- View assigned complaints.
- Update complaint status.
- Upload evidence for completed work.
- Track assigned tasks.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Backend framework |
| React.js | Frontend development |
| JavaScript | Frontend functionality |
| HTML & CSS | User interface |
| PostgreSQL | Database |
| SQLAlchemy | Database ORM |
| JWT | Authentication |
| Axios | API communication |
| Vercel | Frontend deployment |
| Render | Backend deployment |

## Project Architecture

CivicFix follows a frontend-backend architecture.

- **Frontend:** React.js application for user interaction.
- **Backend:** Flask REST API for business logic and authentication.
- **Database:** PostgreSQL for storing users, organizations, complaints, and related records.


```

## Running the Project Locally

### 1. Clone the repository

```bash
git clone https://github.com/redishettysanjana/CivicFix.git
cd CivicFix
```

### 2. Start the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate
```

Install the backend dependencies:

```bash
pip install Flask Flask-Cors Flask-JWT-Extended Flask-Migrate Flask-SQLAlchemy psycopg2-binary python-dotenv
```

Configure the required environment variables in `backend/.env`:

```env
SECRET_KEY=your_secret_key
DATABASE_URL=your_postgresql_database_url
```

Start Flask:

```bash
python run.py
```

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Configure the frontend API URL in `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:5000/api
```

Start React:

```bash
npm run dev
```

Open the local URL displayed in your terminal.

## Future Enhancements

- Email and SMS notifications.
- Improved complaint analytics.
- Map-based complaint locations.
- Mobile-friendly experience.
- Automated complaint prioritization.
