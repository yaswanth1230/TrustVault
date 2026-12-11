# TrustVault AI Usage Journal

## AI Tool

ChatGPT

## Development Period

December 6-10, 2026

## Purpose

AI was used as a development assistant for understanding
requirements, implementation, debugging, security review,
automated testing and deployment guidance.

## Representative Prompts

The following are paraphrased examples of development requests:

- Explain the TrustVault challenge in simple language.
- Recommend a suitable technology stack.
- Guide project setup step by step.
- Implement secure PDF upload and private storage.
- Implement server-side document authorization.
- Implement view and download permissions.
- Implement sharing and immediate access revocation.
- Implement audit logging and soft deletion.
- Strengthen PDF upload validation.
- Create automated security tests.
- Implement tamper-evident audit logging.
- Review production security configuration.
- Deploy the Django application on PythonAnywhere.
- Diagnose deployment errors using server logs.

## AI-Assisted Implementation

- Django authentication and authorization.
- UUID-based document identification.
- Server-side PDF rendering.
- Document permission management.
- PDF upload validation.
- Audit event recording.
- HMAC-SHA256 audit hash chaining.
- Database-level audit protection.
- Automated security testing.
- Production deployment configuration.

## AI Mistakes and Corrections

### 1. Incomplete Audit Visibility

Earlier audit filtering focused on the acting user.

Correction:
Audit visibility was expanded so document owners can
inspect activity involving their documents.

### 2. Incomplete Preview Auditing

Earlier auditing did not cover every protected PDF page request.

Correction:
Page-rendering requests were included in audit logging
and covered by automated tests.

### 3. Insufficient Audit Modification Protection

Ordinary audit logging did not provide adequate
tamper-evident protection.

Correction:
Added hash chaining, model restrictions, database triggers
and an audit integrity verification command.

### 4. Audit Transaction Consistency

Earlier implementation required stronger consistency
between protected actions and audit records.

Correction:
Database transactions were used for relevant operations.
Filesystem transaction limitations remain documented.

### 5. Dependency Size Estimation

AI initially suggested that installing three direct
dependencies would avoid large optional packages.

Actual result:
PyMuPDF installed additional dependencies automatically.
The resulting virtual environment occupied approximately 353 MB.

Correction:
Verified package imports, dependency consistency and
available hosting storage.

### 6. Production Virtual Environment Configuration

The initial deployment failed with:

    ModuleNotFoundError: No module named 'pymupdf'

The application was loading system Python packages
instead of the intended virtual environment packages.

Correction:
Inspected PythonAnywhere error logs, verified installed
package paths and explicitly configured the virtual
environment package path in the WSGI configuration.

The developer subsequently confirmed website accessibility.

## Human Verification

- Executed Django system checks.
- Executed all 53 local automated tests successfully.
- Verified 15 existing local audit records.
- Verified database migrations.
- Verified dependency consistency using pip check.
- Confirmed required package imports.
- Reviewed Git changes and pushed commits.
- Created a private GitHub repository.
- Configured PythonAnywhere production hosting.
- Applied production database migrations.
- Collected 127 static files.
- Reviewed production security warnings.
- Inspected deployment error logs.
- Confirmed public website accessibility.

## Recorded Results

- Automated tests: 53
- Passed: 53
- Failed: 0
- Production deployment: Completed
- Public website accessibility: Confirmed
- Full manual live security testing: Not completed

## Limitations

AI-generated code and recommendations require verification.
Automated tests do not guarantee complete security.

Audit protection is tamper-evident, not absolutely tamper-proof.

Privileged infrastructure access, external audit checkpoints,
concurrency stress testing and comprehensive penetration
testing remain outside the completed verification scope.

HSTS subdomain and preload settings remain deferred.

No claim is made that every production security scenario
has been manually tested.

## TrustVault 2.1 AI-Assisted Development

AI assisted with email verification, password recovery,
email-based sharing, account settings and security tests.

Issues identified during development:

- Persistent database storage was not activated in settings.
  The storage backend configuration was restored.
- Rotating Django SECRET_KEY would invalidate historical audit hashes.
  Independent audit keys and a historical record boundary were added.
- An interactive rotation command displayed secret values.
  The exposed active keys were rotated again without printing them.
- The audit verification test initially failed because test database
  IDs overlapped the historical record boundary.
  Test-specific settings corrected the issue.

Final local result: 68 automated tests passed and
24 historical audit records verified.
