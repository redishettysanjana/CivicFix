# CivicFix – Community Complaint Management System

**CivicFix** is a web-based Community Complaint Management System designed to simplify how residents report and track issues related to government departments and housing societies.

The platform connects residents, administrators, and officers through a centralized system that improves complaint tracking, assignment, communication, and resolution.

## Live Demo

**Website:** https://civic-fix-gray.vercel.app/

## Features

### User Authentication
- User registration and login.
- Secure authentication using JWT.
- Role-based access control.
- Organization creation and join requests.

### Resident
- Submit community complaints.
- Edit or cancel complaints before they are reviewed.
- Track complaint status and history.
- View complaint updates and notifications.
- Confirm complaint resolution.
- Reopen complaints when necessary.
- View uploaded resolution evidence.
- Submit feedback.

### Administrator
- View complaint statistics and dashboard.
- Manage complaints.
- Assign complaints to officers.
- Review and approve organization join requests.
- Manage departments and organization members.
- Monitor complaint progress and audit logs.
- Configure escalation rules.

### Officer
- View assigned complaints.
- Update complaint status.
- Upload evidence for completed work.
- Track assigned tasks.

### Evidence Management
- Upload complaint resolution evidence.
- Store files in private Supabase Storage.
- Restrict evidence access based on user roles and complaint membership.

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
| Supabase Storage | Evidence file storage |
| Vercel | Frontend deployment |
| Render | Backend deployment |

## Project Architecture

CivicFix follows a frontend-backend architecture.

- **Frontend:** React.js application for user interaction.
- **Backend:** Flask REST API for business logic, authentication, and complaint management.
- **Database:** PostgreSQL for storing users, organizations, complaints, and related records.
- **File Storage:** Supabase Storage for securely storing complaint evidence.

## Application Screenshots

### Home Page
<img src="docs/screenshots/home.png" width="800">

### Admin Dashboard
<img src="docs/screenshots/admin-dashboard.png" width="800">

### Resident Dashboard
<img src="docs/screenshots/resident-dashboard.png" width="800">

### Officer Dashboard
<img src="docs/screenshots/officer-dashboard.png" width="800">

### Complaint Management
<img src="docs/screenshots/complaints.png" width="800">

## Future Enhancements

- Email and SMS notifications.
- Improved complaint analytics.
- Map-based complaint locations.
- Further mobile-friendly improvements.
- Automated complaint prioritization.
---

**Developed as a Final-Year Computer Science Engineering Project.**
