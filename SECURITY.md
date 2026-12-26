# Security Policy

## Scope

BloodBridge AI is an educational and operational analytics demonstration platform using public benchmark data and synthetic datasets.

## Reporting a Vulnerability

If you discover a security issue (for example, unsafe deserialization, CSV parsing vulnerabilities, or accidental exposure of secrets/PII), please report it privately via GitHub Security Advisories on `Sidtyagi001/BloodBridge-AI` rather than posting exploit details in a public issue.

## Safe Defaults

- No API keys or credentials are required for local demonstration mode.
- `.env`, `*.db`, and `*.joblib` model binaries are excluded via `.gitignore`.
- Uploaded CSVs are validated in memory via `src/data/schemas.py` before activation.
- For production deployments, always place the app behind HTTPS authentication and use PostgreSQL with encrypted storage.
