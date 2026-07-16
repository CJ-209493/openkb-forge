# Security

## Supported deployment boundary

OpenKB Forge 0.1 is intended for local development or deployment behind an
authenticated reverse proxy. The built-in API does not provide identity,
authorization, tenant isolation, malware scanning, or content moderation.

## Sensitive data

- Keep `data/`, uploaded files, generated OpenKB wikis, logs, and `.env` files
  out of source control.
- Use environment variables or a secret manager for API keys.
- Do not expose the service directly to the public internet.
- Apply organization-specific retention and access-control policies to runtime
  volumes and backups.
- Treat Markdown as sensitive even when the original binary is not retained;
  it contains the text sent to the configured LLM.

## Reporting vulnerabilities

Use the GitHub repository's private security advisory feature. Do not include
real documents, credentials, private URLs, or model transcripts in a report.

