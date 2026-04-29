import sqlite3
from flask import g
import os

DATABASE = 'job_portal.db'

def get_db():
    from app import app
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'user'
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        company TEXT NOT NULL,
        location TEXT NOT NULL,
        description TEXT NOT NULL,
        salary TEXT,
        posted_date TEXT NOT NULL
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        resume TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        FOREIGN KEY (job_id) REFERENCES jobs(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # Seed admin user
    from werkzeug.security import generate_password_hash
    admin = c.execute("SELECT id FROM users WHERE email='admin@jobportal.com'").fetchone()
    if not admin:
        c.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ('Admin', 'admin@jobportal.com', generate_password_hash('admin123'), 'admin')
        )

    # Seed sample jobs
    jobs_count = c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    if jobs_count == 0:
        sample_jobs = [
            ('Senior Python Developer', 'TechCorp Inc.', 'San Francisco, CA',
             'We are looking for a Senior Python Developer with 5+ years of experience in Django/Flask. You will lead backend development, architect scalable systems, and mentor junior developers. Strong experience with PostgreSQL, Redis, and AWS required.',
             '$130,000 - $160,000', '2024-01-15'),
            ('UX/UI Designer', 'Creative Studio', 'New York, NY',
             'Join our design team to create exceptional user experiences. You will work on product design, conduct user research, create wireframes and prototypes. Proficiency in Figma, strong portfolio required.',
             '$90,000 - $120,000', '2024-01-18'),
            ('Data Scientist', 'DataWave Analytics', 'Austin, TX',
             'Seeking a Data Scientist to build ML models and derive actionable insights. Experience with Python, TensorFlow/PyTorch, and data visualization tools required. PhD or Masters in relevant field preferred.',
             '$120,000 - $150,000', '2024-01-20'),
            ('Frontend React Developer', 'StartupX', 'Remote',
             'Build modern web applications using React, TypeScript, and GraphQL. You will work closely with our product team to deliver high-quality features. 3+ years React experience required.',
             '$100,000 - $130,000', '2024-01-22'),
            ('DevOps Engineer', 'CloudSystems Ltd.', 'Seattle, WA',
             'Manage and scale our cloud infrastructure on AWS. Experience with Kubernetes, Terraform, CI/CD pipelines required. Strong Linux background and scripting skills needed.',
             '$125,000 - $155,000', '2024-01-25'),
            ('Product Manager', 'InnovateTech', 'Chicago, IL',
             'Lead product strategy and roadmap for our B2B SaaS platform. Work cross-functionally with engineering, design, and sales. 4+ years PM experience, strong analytical skills required.',
             '$110,000 - $140,000', '2024-01-28'),
        ]
        c.executemany(
            'INSERT INTO jobs (title, company, location, description, salary, posted_date) VALUES (?,?,?,?,?,?)',
            sample_jobs
        )

    conn.commit()
    conn.close()

    from app import app
    @app.teardown_appcontext
    def close_db(error):
        db = g.pop('db', None)
        if db is not None:
            db.close()
