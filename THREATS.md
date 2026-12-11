# TrustVault Threat Model

## Objective

Protect confidential documents against unauthorized access,
disclosure, modification and misuse.

## Trust Boundaries

- Unauthenticated visitors
- Authenticated document owners
- Authorized document recipients
- Unauthorized authenticated users
- Application administrators
- Database and hosting infrastructure

Client-side requests are treated as untrusted.
Authorization decisions are enforced on the server.

## Threats, Mitigations and Verification

| Threat | Mitigation | Verification |
|---|---|---|
| Anonymous document access | Authentication required | Anonymous access tests |
| IDOR and UUID manipulation | Server-side permission checks | Unauthorized document access tests |
| Access after revocation | Permission checks on subsequent requests | Revoked preview, page and download tests |
| Unauthorized downloads | Separate view and download permissions | View-only download denial tests |
| Unauthorized sharing | Document ownership verification | Non-owner sharing tests |
| Unauthorized deletion | Ownership checks and soft deletion | Non-owner deletion tests |
| Direct private file access | Non-public document storage | Direct file access denial tests |
| Audit event omission | Explicit logging of protected actions | Audit event count tests |
| Audit modification | HMAC-SHA256 hash chaining | Hash integrity tests |
| Audit record deletion | Model restrictions and database triggers | Audit deletion protection tests |
| Audit record updates | Database triggers and model restrictions | Audit update protection tests |
| Unauthorized audit visibility | User and document-owner filtering | Audit visibility tests |
| Admin audit modification | Read-only Django administration | Admin permission tests |
| SQL injection | Django ORM | Framework-level mitigation |
| CSRF attacks | Django CSRF middleware | CSRF protection test |
| Unsafe file uploads | PDF validation and parsing checks | PDF upload validation tests |
| Session interception | HTTPS and secure cookies | Production configuration review |
| Clickjacking | X-Frame-Options DENY | Configuration review |
| MIME sniffing | Content-Type nosniff protection | Configuration review |
| Browser caching | Cache-control on protected responses | Preview cache-control test |

## Challenge Security Gates

### G1 - Unauthorized Access

Authentication and server-side authorization protect
document preview, page rendering and download endpoints.

### G2 - Revocation

Permissions are checked on subsequent protected requests.
Revoked users cannot continue accessing protected documents
through previously known URLs.

### G3 - Permission Enforcement

View-only and download permissions are enforced separately
on the server.

### G4 - Owner Control

Document ownership is verified before sharing,
permission changes, revocation and deletion.

### G5 - Audit Integrity

Audit events record the actor, action, document and timestamp.

Audit protection includes:

- HMAC-SHA256 entry hashes.
- Previous-entry hash linking.
- Database-level update and deletion restrictions.
- Read-only administration.
- Audit integrity verification command.
- Owner-scoped audit visibility.

## Automated Security Test Results

- Total tests: 53
- Passed: 53
- Failed: 0

These results are from local automated test execution.
They do not constitute an independent penetration test.

## Residual Risks

- Screenshots and external camera recording.
- Previously downloaded documents.
- Compromised credentials.
- Privileged database or infrastructure access.
- Denial-of-service attacks.
- Audit tail truncation without an external checkpoint.
- Historical audit verification after signing-secret rotation.
- Historical records created before hash-chain migration
  cannot be independently proven authentic.
- Concurrent audit writes have not been stress-tested.
- Filesystem writes are not fully transactional with database writes.
- Hosting and infrastructure misconfiguration.

## Deployment Security

- DEBUG disabled.
- HTTPS enabled.
- Secret key stored in a restricted environment file.
- Explicit allowed host configuration.
- Persistent SQLite database.
- Private document storage.
- No public mapping for uploaded documents.
- HSTS subdomain and preload settings deferred.

## Verification Status

Local automated security testing completed successfully.
Production deployment completed and website accessibility
was confirmed by the developer.

Full manual production security testing remains incomplete.

## Email Authentication Security

- OTPs expire after five minutes.
- OTPs are hashed with an additional secret-key HMAC.
- OTPs are bound to session, account and purpose.
- Successful OTPs cannot be reused.
- Maximum five incorrect attempts per code.
- Server-side resend cooldown and request rate limits.
- Password reset authorization expires after five minutes.
- Existing account email linking requires the current password.
- Email-based sharing resolves verified email addresses.

### Remaining Limitations

- Production PostgreSQL and email delivery require live testing.
- Password login does not yet have dedicated application rate limiting.
- Password recovery response timing may reveal account existence.
- Privileged database administrators remain outside the audit threat boundary.
- Historical audit keys were exposed during local development.
  Historical hash verification cannot prove authenticity against
  someone possessing those keys.
- No external audit-chain checkpoint is implemented.
- Existing filesystem uploads are not automatically migrated to database storage.
