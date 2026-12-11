# TrustVault

TrustVault is a secure document-sharing web application
designed to protect sensitive documents through server-side
authorization, permission management and tamper-evident audit logging.

## Live Application

https://yaswanth1230.pythonanywhere.com/

## Features

- User registration and authentication
- Secure PDF upload and validation
- Private document storage
- UUID-based document identification
- Server-side PDF preview
- View-only and download permissions
- Owner-controlled document sharing
- Immediate access revocation
- Soft deletion
- Append-only audit logging
- HMAC-SHA256 audit hash chaining
- Audit integrity verification
- Database-level audit modification protection
- Read-only audit administration
- CSRF protection
- HTTPS production configuration

## Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python and Django
- Database: SQLite
- PDF Processing: PyMuPDF
- Hosting: PythonAnywhere
- Version Control: Git and GitHub

## Installation

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

   pip install -r requirements.txt

4. Create a .env file using .env.example.
5. Configure a unique SECRET_KEY.
6. Apply database migrations:

   python manage.py migrate

7. Start the development server:

   python manage.py runserver

## Security Architecture

- Documents are stored outside publicly served static directories.
- Every protected document request checks server-side permissions.
- Document owners control sharing and revocation.
- View-only users cannot access the download endpoint.
- Revoked permissions are checked on subsequent requests.
- Audit records are linked using HMAC-SHA256 hashes.
- Database triggers prevent ordinary audit updates and deletions.
- Audit records are read-only through Django administration.

## Security Testing

Run automated tests:

    python manage.py test

Latest local automated test results:

- Total tests: 53
- Passed: 53
- Failed: 0

## Audit Integrity Verification

Run:

    python manage.py verify_audit

This command validates the audit hash chain and detects
inconsistent or modified records.

## Production Deployment

- Hosting: PythonAnywhere
- Python version: 3.13
- Database: Persistent SQLite
- DEBUG: False
- HTTPS enabled
- Private document storage
- Environment-based secret management

## Security Limitations

- View-only access cannot prevent screenshots or camera recording.
- Revocation cannot recover previously downloaded documents.
- Privileged infrastructure administrators may bypass database protections.
- Audit tail truncation cannot be detected reliably without an external checkpoint.
- Changing the audit signing secret affects historical verification.
- HSTS subdomain and preload settings remain deferred.
- Full manual production security testing has not been completed.
- Free hosting requires periodic renewal.

## Project Status

Core implementation completed.
All 53 local automated tests passed.
Production deployment completed.
The public application is accessible.
Full manual live security verification remains incomplete.

## TrustVault 2.1

- Mandatory email verification for new registrations.
- Real six-digit email OTP delivery using Brevo.
- Login using username or verified email.
- OTP-based password recovery.
- Existing account email verification.
- Document sharing using username or verified email.
- Persistent private PDF storage with PostgreSQL.
- Independent audit signing keys.

### Testing

All 68 automated tests passed locally using SQLite.
All 24 existing local audit records passed integrity verification.

Production deployment requires BREVO_API_KEY,
BREVO_SENDER_EMAIL and secure environment-specific keys.
