# Data Privacy, Security & Responsible AI Governance

## Core Position

BloodBridge AI is an **operational analytics and educational demonstration platform**, **not** a medical device or clinical decision system.

## Strict Safety Boundaries

BloodBridge AI **never**:

- Predicts medical eligibility for blood donation.
- Recommends whether an individual person should donate.
- Determines ABO/Rh blood compatibility for transfusion.
- Recommends clinical transfusion decisions.
- Replaces qualified blood bank staff or regulatory standards.

All medical eligibility screening, donation interval enforcement, infectious-disease testing, compatibility cross-matching, storage temperature compliance, and blood release decisions must follow local regulations and qualified clinical protocols.

## Privacy & Data Minimization

- **Public Demo Data Only:** The repository contains only anonymized public benchmark data (`transfusion.data`) and deterministically generated synthetic operational data.
- **No PII Stored:** No names, phone numbers, addresses, medical records, national IDs, or individual donor identifiers are collected, logged, displayed, or committed.
- **Aggregate Reporting:** Donor Intelligence views present segment-level statistics and hypothetical profile scoring rather than personal donor lists.

## Requirements for Future Real-World Deployment

Before connecting BloodBridge AI to any authorized hospital or blood bank system, organizations should implement:

1. **Consent & Legal Basis:** Documented donor consent and compliance with applicable health-data protection laws (e.g., HIPAA, GDPR, DPDP Act).
2. **Authentication & RBAC:** Role-based access control, SSO/MFA, and session expiration (Streamlit demo has no authentication by default).
3. **Encryption:** TLS in transit and encryption at rest for PostgreSQL / object storage.
4. **Audit Logging:** Tamper-evident logs for data uploads, threshold changes, and export actions.
5. **Retention & Deletion:** Automated retention schedules for operational logs and donor outreach records.
6. **Clinical Oversight:** Human-in-the-loop review before any campaign outreach or inventory redistribution.
