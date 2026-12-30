# Biometric and PII compliance gate

Mandatory before releasing face recognition, face analysis or document OCR that extracts personal data. This is engineering guidance, not legal advice; involve legal counsel for the jurisdiction.

## Checklist
- [ ] Lawful basis documented: consent or another basis. Face templates are special-category biometric data under GDPR Art. 9; other regimes (Illinois BIPA, CCPA and similar) add their own duties.
- [ ] Purpose limitation: what is captured, why, and who can access it is written down.
- [ ] Retention: no raw images, face embeddings or extracted PII are logged or kept without a documented retention period and a working deletion mechanism.
- [ ] Deletion requests: a person can ask what is stored and have it deleted; the process is documented.
- [ ] Demographic bias test: accuracy measured per demographic group before deployment; do not rely on one aggregate number (NIST FRVT reports differential performance across groups).
- [ ] Recognition backend: prefer modern embedding models (ArcFace-style) over lightweight dlib-style fallbacks except in low-resource cases, and evaluate false match and false non-match rates at the operating threshold.
- [ ] Human review: low-confidence OCR fields and low-confidence matches route to a person; no fully automated adverse decision on a biometric match alone.
- [ ] Transparency: people affected (access control, surveillance) are told what is captured and for how long.
- [ ] Security: embeddings and images encrypted at rest and in transit; access logged.
- [ ] Sign-off recorded (legal, security, product owner) or each item marked not applicable with a reason.
