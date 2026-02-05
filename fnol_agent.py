import pdfplumber
import re
import json
from typing import Dict, List

MANDATORY_FIELDS = [
    "Policy Number",
    "Policyholder Name",
    "Effective Dates",
    "Incident Date",
    "Incident Time",
    "Incident Location",
    "Incident Description",
    "Claimant",
    "Contact Details",
    "Asset ID",
    "Estimated Damage",
    "Claim Type",
    "Attachments",
    "Initial Estimate"
]

FRAUD_KEYWORDS = ["fraud", "inconsistent", "staged"]

def extract_text(file_path: str) -> str:
    if file_path.lower().endswith(".txt"):
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
    return text

def clean_value(value):
    if not value:
        return None

    value = value.strip()

    if len(value) < 5:
        return None

    if value.isupper():
        return None

    boilerplate_phrases = [
        "additional remarks",
        "may be attached",
        "acord 101",
        "schedule",
        "see attached",
        "if more space is required"
    ]

    lower_value = value.lower()
    if any(phrase in lower_value for phrase in boilerplate_phrases):
        return None

    forbidden = [
        "contact", "insured", "where", "phone", "owner",
        "police", "loss", "date", "time", "address"
    ]

    if any(word in value.upper() for word in forbidden):
        return None

    return value


def extract_fields(text: str) -> dict:

    def search(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            return None
        return clean_value(match.group(1))

    extracted = {
        "policyNumber": search(r"POLICY NUMBER\s*[:\-]?\s*(\S+)"),
        "policyholderName": search(r"NAME OF INSURED\s*\(.*?\)\s*(.*)"),
        "effectiveDates": None,

        "incidentDate": search(r"DATE OF LOSS\s*\(.*?\)\s*(\S+)"),
        "incidentTime": None,
        "incidentLocation": search(r"LOCATION OF LOSS\s*(.*)"),
        "incidentDescription": search(r"DESCRIPTION OF ACCIDENT\s*(.*)"),

        "claimant": None,
        "thirdParties": None,
        "contactDetails": None,

        "assetType": "Automobile" if "AUTOMOBILE LOSS NOTICE" in text else None,
        "assetId": search(r"V\.?I\.?N\.?\s*[:\-]?\s*(\S+)"),
        "estimatedDamage": search(r"ESTIMATE AMOUNT\s*[:\-]?\s*(\S+)"),

        "claimType": None,
        "attachments": "ACORD 101" if "ACORD 101" in text else None,
        "initialEstimate": None
    }

    return extracted




def find_missing_fields(extracted: Dict) -> List[str]:
    missing = []

    mapping = {
        "Policy Number": "policyNumber",
        "Policyholder Name": "policyholderName",
        "Effective Dates": "effectiveDates",
        "Incident Date": "incidentDate",
        "Incident Time": "incidentTime",
        "Incident Location": "incidentLocation",
        "Incident Description": "incidentDescription",
        "Claimant": "claimant",
        "Contact Details": "contactDetails",
        "Asset ID": "assetId",
        "Estimated Damage": "estimatedDamage",
        "Claim Type": "claimType",
        "Attachments": "attachments",
        "Initial Estimate": "initialEstimate"
    }

    for field, key in mapping.items():
        if not extracted.get(key):
            missing.append(field)

    return missing



def route_claim(extracted: Dict, missing_fields: List[str], raw_text: str) -> (str, str):

    if missing_fields:
        return "Manual Review", "One or more mandatory FNOL fields are missing."

    if any(word in raw_text.lower() for word in FRAUD_KEYWORDS):
        return "Investigation Flag", "Incident description contains potential fraud indicators."

    if extracted.get("claimType") == "injury":
        return "Specialist Queue", "Claim involves injury and requires specialist handling."

    try:
        amount = float(re.sub(r"[^\d.]", "", extracted.get("estimatedDamage", "")))
        if amount < 25000:
            return "Fast-track", "Estimated damage is below 25,000."
    except:
        pass

    return "Manual Review", "Claim does not meet auto-routing criteria."

def process_fnol(file_path: str) -> Dict:
    text = extract_text(file_path)
    extracted = extract_fields(text)
    missing = find_missing_fields(extracted)
    route, reason = route_claim(extracted, missing, text)

    return {
        "extractedFields": extracted,
        "missingFields": missing,
        "recommendedRoute": route,
        "reasoning": reason
    }


if __name__ == "__main__":
    file_path = "sample_fnol.pdf"  
    result = process_fnol(file_path)
    print(json.dumps(result, indent=2))
