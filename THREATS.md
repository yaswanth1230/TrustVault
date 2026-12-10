# TrustVault Threat Model

## Objective

Protect confidential documents against unauthorized access,
modification, disclosure and misuse.

## Threats and Mitigations

| Threat | Mitigation |
|---|---|
| Unauthorized document access | Authentication and server-side authorization |
| Document ID manipulation | UUID identifiers and permission checks |
| Access after revocation | Permission validation on protected requests |
| Unauthorized downloads | Separate view and download permissions |
| Unauthorized sharing | Document ownership verification |
| Unauthorized deletion | Ownership verification and soft deletion |
| Audit log manipulation | Audit event recording; stronger integrity controls require verification |
| SQL injection | Django ORM and parameterized queries |
| CSRF attacks | Django CSRF middleware |
| Unsafe file uploads | PDF validation, size limits and parsing checks |
| Session hijacking | Secure production cookies and HTTPS configuration |
| Clickjacking | X-Frame-Options DENY |
| MIME sniffing | Content-Type nosniff protection |
| Private file exposure | Private storage and authorized file access |
| Browser caching | Cache-control on protected document responses |

## Security Testing

- Automated tests executed: 34
- Passed: 34
- Failed: 0

## Residual Risks

- Screenshots and external camera recording.
- Previously downloaded documents.
- Compromised user credentials.
- Privileged administrator or database access.
- Denial-of-service attacks.
- Hosting and infrastructure misconfiguration.

## Deployment Requirements

- Disable DEBUG.
- Configure HTTPS.
- Protect environment variables.
- Configure trusted hosts.
- Use persistent private document storage.
- Maintain database backups.
- Review HSTS settings before enabling preload.

## Verification Status

Application-level automated security testing completed.
Live infrastructure security verification is pending.