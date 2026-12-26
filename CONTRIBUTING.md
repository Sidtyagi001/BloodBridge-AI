# Contributing to BloodBridge AI

Thank you for your interest in improving BloodBridge AI!

## Guidelines

1. **Preserve Original Work:** Do not delete or overwrite `Predict_Blood_Donations.ipynb`.
2. **Data Provenance:** Never commit real patient or donor PII. Keep real public benchmark data (`data/sample/`) strictly separated from synthetic demonstration data (`data/synthetic/`).
3. **Safety Boundaries:** Do not add features that claim medical eligibility, blood compatibility, or transfusion recommendations.
4. **Testing:** Add or update unit tests under `tests/` and verify `pytest -v` passes before opening a pull request.
5. **Style:** Keep modules focused, typed where helpful, and documented clearly.

## Pull Request Workflow

```bash
git checkout -b feature/your-change
pytest -v
git commit -m "feat: describe your change"
git push -u origin feature/your-change
```
