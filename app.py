from flask import Flask, render_template, request, redirect, url_for, flash, session
from database import init_db, get_db
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'jobportal_secret_key_2024'

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    db = get_db()
    jobs = db.execute(
        'SELECT * FROM jobs ORDER BY posted_date DESC LIMIT 6'
    ).fetchall()
    stats = {
        'jobs': db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],
        'users': db.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        'applications': db.execute('SELECT COUNT(*) FROM applications').fetchone()[0],
    }
    return render_template('index.html', jobs=jobs, stats=stats)

@app.route('/jobs')
def jobs():
    db = get_db()
    title = request.args.get('title', '')
    location = request.args.get('location', '')
    query = 'SELECT * FROM jobs WHERE 1=1'
    params = []
    if title:
        query += ' AND title LIKE ?'
        params.append(f'%{title}%')
    if location:
        query += ' AND location LIKE ?'
        params.append(f'%{location}%')
    query += ' ORDER BY posted_date DESC'
    jobs = db.execute(query, params).fetchall()
    return render_template('jobs.html', jobs=jobs, title=title, location=location)

@app.route('/job/<int:job_id>')
def job_detail(job_id):
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    if not job:
        flash('Job not found.', 'error')
        return redirect(url_for('jobs'))
    applied = False
    if 'user_id' in session:
        app_check = db.execute(
            'SELECT id FROM applications WHERE job_id=? AND user_id=?',
            (job_id, session['user_id'])
        ).fetchone()
        applied = app_check is not None
    return render_template('job_detail.html', job=job, applied=applied)

@app.route('/apply/<int:job_id>', methods=['GET', 'POST'])
@login_required
def apply(job_id):
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    if not job:
        flash('Job not found.', 'error')
        return redirect(url_for('jobs'))
    existing = db.execute(
        'SELECT id FROM applications WHERE job_id=? AND user_id=?',
        (job_id, session['user_id'])
    ).fetchone()
    if existing:
        flash('You have already applied for this job.', 'error')
        return redirect(url_for('job_detail', job_id=job_id))
    if request.method == 'POST':
        resume = request.form.get('resume', '').strip()
        if not resume:
            flash('Please provide your resume/cover letter.', 'error')
            return render_template('apply.html', job=job)
        db.execute(
            'INSERT INTO applications (job_id, user_id, resume, status) VALUES (?, ?, ?, ?)',
            (job_id, session['user_id'], resume, 'pending')
        )
        db.commit()
        flash('Application submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('apply.html', job=job)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not all([name, email, password, confirm]):
            flash('All fields are required.', 'error')
            return render_template('register.html')
        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('register.html')
        db = get_db()
        if db.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone():
            flash('Email already registered.', 'error')
            return render_template('register.html')
        hashed = generate_password_hash(password)
        db.execute(
            'INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
            (name, email, hashed, 'user')
        )
        db.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not email or not password:
            flash('Email and password are required.', 'error')
            return render_template('login.html')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('admin_dashboard') if user['role'] == 'admin' else url_for('dashboard'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    applications = db.execute(
        '''SELECT a.*, j.title, j.company, j.location
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           WHERE a.user_id = ?
           ORDER BY a.id DESC''',
        (session['user_id'],)
    ).fetchall()
    return render_template('dashboard.html', applications=applications)

@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    jobs = db.execute('SELECT * FROM jobs ORDER BY posted_date DESC').fetchall()
    apps = db.execute(
        '''SELECT a.*, j.title as job_title, u.name as applicant_name, u.email
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           JOIN users u ON a.user_id = u.id
           ORDER BY a.id DESC'''
    ).fetchall()
    stats = {
        'jobs': len(jobs),
        'applications': len(apps),
        'pending': sum(1 for a in apps if a['status'] == 'pending'),
        'users': db.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
    }
    return render_template('admin_dashboard.html', jobs=jobs, apps=apps, stats=stats)

@app.route('/admin/post-job', methods=['GET', 'POST'])
@admin_required
def post_job():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        company = request.form.get('company', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        salary = request.form.get('salary', '').strip()
        if not all([title, company, location, description]):
            flash('Title, company, location and description are required.', 'error')
            return render_template('post_job.html')
        db = get_db()
        db.execute(
            'INSERT INTO jobs (title, company, location, description, salary, posted_date) VALUES (?, ?, ?, ?, ?, ?)',
            (title, company, location, description, salary, datetime.now().strftime('%Y-%m-%d'))
        )
        db.commit()
        flash('Job posted successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('post_job.html')

@app.route('/admin/edit-job/<int:job_id>', methods=['GET', 'POST'])
@admin_required
def edit_job(job_id):
    db = get_db()
    job = db.execute('SELECT * FROM jobs WHERE id=?', (job_id,)).fetchone()
    if not job:
        flash('Job not found.', 'error')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        company = request.form.get('company', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()
        salary = request.form.get('salary', '').strip()
        if not all([title, company, location, description]):
            flash('Required fields missing.', 'error')
            return render_template('post_job.html', job=job, editing=True)
        db.execute(
            'UPDATE jobs SET title=?, company=?, location=?, description=?, salary=? WHERE id=?',
            (title, company, location, description, salary, job_id)
        )
        db.commit()
        flash('Job updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('post_job.html', job=job, editing=True)

@app.route('/admin/delete-job/<int:job_id>', methods=['POST'])
@admin_required
def delete_job(job_id):
    db = get_db()
    db.execute('DELETE FROM applications WHERE job_id=?', (job_id,))
    db.execute('DELETE FROM jobs WHERE id=?', (job_id,))
    db.commit()
    flash('Job deleted.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/update-status/<int:app_id>', methods=['POST'])
@admin_required
def update_status(app_id):
    status = request.form.get('status')
    if status in ['pending', 'reviewing', 'accepted', 'rejected']:
        db = get_db()
        db.execute('UPDATE applications SET status=? WHERE id=?', (status, app_id))
        db.commit()
        flash('Application status updated.', 'success')
    return redirect(url_for('admin_dashboard'))

import os

init_db()

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
