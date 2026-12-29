# DemoDesk Onboarding Guide

## Create a workspace

1. Sign up at `https://app.demodesk.example/signup`.
2. Choose a workspace name and data residency region.
3. Invite teammates from **Settings → Team**.
4. Connect a support email address under **Settings → Channels**.

## Publish the first knowledge base

1. Open **Knowledge → Bases** and create a base named `Customer Help Center`.
2. Upload Markdown, PDF, HTML, DOCX, CSV, or TXT files.
3. Wait until each document status is `indexed`.
4. Ask Demo Assistant a question such as "How do I reset a customer password?"

Indexing usually completes in under a minute for files smaller than 5 MB. Files larger than 25 MB are rejected.

## Recommended first automations

- Route billing tickets to the Finance queue.
- Apply a 4-hour first-response SLA on Growth and Enterprise plans.
- Send a CSAT survey 2 hours after a ticket is marked solved.

## Common setup errors

- **Channel verification failed**: the DNS TXT record is missing or cached. Wait 15 minutes and retry.
- **SSO login loop**: the ACS URL in the identity provider does not match the workspace ACS URL.
- **Assistant says it has no information**: the relevant article is unpublished or belongs to a different knowledge base.
