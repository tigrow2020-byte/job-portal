# TalentBridge — Job Portal

A full-featured Job Portal built with Python Flask and SQLite.

## Quick Start

```bash
pip install flask werkzeug
python app.py
```

Open: http://localhost:5000

## Admin Login
- Email: admin@jobportal.com  
- Password: admin123

## Features
- User registration & login
- Browse & search jobs by title/location
- Apply for jobs with resume/cover letter
- Admin panel: post, edit, delete jobs
- Admin: view all applications, update status
- Responsive design with flash messages

## File Structure
```
job_portal/
├── app.py          # Main Flask application & routes
├── database.py     # DB init, seeding, connection helpers
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/
    ├── base.html
    ├── index.html
    ├── jobs.html
    ├── job_detail.html
    ├── apply.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── admin_dashboard.html
    └── post_job.html
```
