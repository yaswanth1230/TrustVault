# TrustVault

TrustVault is a secure document-sharing web application
designed to protect sensitive documents through server-side
authorization, permission management and audit logging.

## Features

- User registration and authentication
- Secure PDF upload and validation
- Private document storage
- UUID-based document identification
- Server-side PDF preview
- View-only and download permissions
- Secure document sharing
- Immediate access revocation
- Soft deletion
- Audit logging
- CSRF protection
- Production security configuration

## Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python and Django
- Database: SQLite
- PDF Processing: PyMuPDF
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

## Security Testing

Run the automated tests:

    python manage.py test

The latest recorded test execution passed all 34 tests.

## Security Limitations

- View-only permissions cannot completely prevent screenshots.
- Revocation cannot recover previously downloaded documents.
- Audit logging does not guarantee tamper-proof storage.
- Production deployment requires HTTPS and persistent storage.
- HSTS subdomain and preload settings require domain verification.

## Project Status

Core application implementation and automated security
testing completed.

Production deployment and live environment verification
are pending.