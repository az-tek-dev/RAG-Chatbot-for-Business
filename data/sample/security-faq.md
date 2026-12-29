# Security and Access FAQ

## Authentication

DemoDesk supports email/password, Google SSO on Growth and Enterprise, and SAML SSO on Enterprise. Session tokens expire after 12 hours of inactivity. Administrators can force a workspace-wide logout from **Settings → Security**.

## API access

Every request to the DemoDesk API must include:

- `X-API-Key`: workspace API key
- `X-Tenant-Id`: tenant identifier

API keys can be rotated from **Settings → Developers**. Old keys remain valid for 24 hours after rotation.

## Data handling

Uploaded knowledge-base files are stored in the tenant region. Document text is chunked, embedded, and stored in a tenant-isolated vector collection. Deleting a document removes the original file, metadata, and vector chunks.

Demo Assistant answers only from retrieved tenant documents. It is instructed to refuse questions that are not supported by the knowledge base.

## Incident reporting

Report suspected security issues to `security@demo.example`. Include the workspace ID, timestamp, and a short description. Do not send customer PII in the first report.

## Retention

Deleted tickets are retained for 30 days, then permanently removed. Audit logs on Enterprise are retained for 365 days.
