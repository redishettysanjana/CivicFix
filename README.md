# CivicFix – Complaint Management System

CivicFix is a web-based complaint management system that helps residents report issues to government departments and housing societies. It allows administrators to manage complaints, assign officers, and track resolution progress.

## Features

- User registration and login
- Role-based access for Residents, Admins, and Officers
- Submit and track complaints
- Admin dashboard for complaint management
- Assign complaints to officers
- Update complaint status and track progress
- Upload resolution evidence
- Resident feedback and complaint reopening
- Notifications and complaint history

## Tech Stack

**Frontend:** React.js, Vite, JavaScript, Axios

**Backend:** Python, Flask, Flask REST APIs

**Database:** PostgreSQL, SQLAlchemy

**Authentication:** JWT

## Project Structure

```text
CivicFix/
├── backend/
│   └── app/
│       ├── models/
│       ├── routes/
│       ├── services/
│       └── utils/
└── frontend/
    └── src/
        ├── assets/
        ├── components/
        ├── context/
        ├── pages/
        └── services/
```

## How to Run the Project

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

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your PostgreSQL database and environment variables, then run:

```bash
python run.py
```

Backend runs at `http://127.0.0.1:5000`.

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at the local URL displayed by Vite.
