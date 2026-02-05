FNOL Claim Processing Agent

This project implements a lightweight agent to process First Notice of Loss (FNOL) documents.

Features:
- Extracts structured FNOL fields from PDF/TXT documents
- Detects missing or incomplete mandatory fields
- Applies rule-based routing logic
- Produces explainable JSON output

Routing Rules:
- Missing mandatory fields → Manual Review
- Estimated damage < 25,000 → Fast-track
- Fraud-related keywords → Investigation Flag
- Injury claims → Specialist Queue

Run:
python fnol_agent.py
