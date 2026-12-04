# Smart Panchayat Library Management System

A starter library management website built with Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Home page and public book catalogue/search
- Student registration (name, register number, mobile, address)
- Admin login
- Add/list books (book ID, name, author, quantity)
- Issue books to registered students with a due date
- Return books and automatically update available quantity
- Admin dashboard with student/book/issue/availability counts
- Issue and return history

## Run locally
1. Install Python 3.10 or newer.
2. Extract this ZIP and open the folder in VS Code.
3. Open the VS Code terminal in this folder.
4. Run:

   ```bash
   python -m venv .venv
   ```

   Windows:
   ```bash
   .venv\Scripts\activate
   ```

   macOS/Linux:
   ```bash
   source .venv/bin/activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Set a private admin password before first run.

   Windows PowerShell:
   ```powershell
   $env:LIBRARY_ADMIN_USER="admin"
   $env:LIBRARY_ADMIN_PASSWORD="Choose-A-Strong-Password"
   $env:FLASK_SECRET_KEY="put-a-long-random-secret-here"
   ```

   macOS/Linux:
   ```bash
   export LIBRARY_ADMIN_USER="admin"
   export LIBRARY_ADMIN_PASSWORD="Choose-A-Strong-Password"
   export FLASK_SECRET_KEY="put-a-long-random-secret-here"
   ```

7. Start the website:

   ```bash
   python app.py
   ```

8. Open http://127.0.0.1:5000

Admin login:
- Username: `admin`
- Password: the value you set in `LIBRARY_ADMIN_PASSWORD`

The first run creates `library.db` automatically. If you change the admin username/password after the database has already been created, the existing admin account is not automatically overwritten.

## Important before public deployment
- Do not deploy with the sample Flask secret key or a weak admin password.
- Use HTTPS and set environment variables in your hosting provider.
- This starter version has no student login; registration is public and only the admin can view student records.
- The mobile number and address are personal information. Collect only what the library genuinely needs, restrict access, and tell students how the information will be used.
- Add backups and test restore procedures before using it for real library records.
- This is a starter project; add CSRF protection, rate limiting, password reset/change, audit logs and production deployment settings before using it for a real public service.
