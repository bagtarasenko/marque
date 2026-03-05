"""
MarQue - Class Schedule Fetcher
Fetches ALL classes from Marquette's public API and saves to CSV
"""

import requests
import json
import csv
import time

API_URL = "https://bulletin.marquette.edu/class-search/api/"

# All subject codes at Marquette (common ones)
SUBJECTS = [
    "ACCO", "ACEN", "ADPR", "AFAS", "ANTH", "ARBC", "BIEN", "BIOL", 
    "BUAD", "CEEN", "CHEM", "CHNS", "CLAS", "CMST", "COEN", "COSC",
    "ECON", "EDUC", "EECE", "ELEN", "ENGL", "FINA", "FREN", "GEEN",
    "GRMN", "HIST", "INBU", "INSY", "ITAL", "JOUR", "MATH", "MEEN",
    "MUSI", "NURS", "PHIL", "PHTH", "PHYS", "POSC", "PSYC", "SOCI",
    "SPAN", "THEO"
]

def fetch_classes(subject, term_code="1820"):
    """Fetch classes for a given subject."""
    payload = {
        "other": {"srcdb": term_code},
        "criteria": [{"field": "subject", "value": subject}]
    }
    
    params = {
        "page": "fose",
        "route": "search",
        "subject": subject
    }
    
    try:
        response = requests.post(
            API_URL,
            params=params,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"  Error fetching {subject}: {e}")
    
    return None


def fetch_all_classes():
    """Fetch classes from all subjects."""
    all_classes = []
    
    for subject in SUBJECTS:
        print(f"Fetching {subject}...")
        data = fetch_classes(subject)
        
        if data and "results" in data:
            for course in data["results"]:
                # Only include classes that have meeting times
                meets = course.get("meets", "")
                if meets and meets != "TBA":
                    all_classes.append({
                        "code": course.get("code", ""),
                        "title": course.get("title", ""),
                        "meets": meets,
                        "enrolled": course.get("total", 0),
                        "instructor": course.get("instr", ""),
                        "building": course.get("bldg", ""),
                        "room": course.get("room", "")
                    })
            print(f"  Found {len(data['results'])} classes")
        
        # Small delay to be nice to the server
        time.sleep(0.5)
    
    return all_classes


def save_to_csv(classes, filename="data/all_classes.csv"):
    """Save classes to CSV file."""
    if not classes:
        print("No classes to save")
        return
    
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=classes[0].keys())
        writer.writeheader()
        writer.writerows(classes)
    
    print(f"\nSaved {len(classes)} classes to {filename}")


def parse_meeting_time(meets):
    """
    Parse meeting time string into structured data.
    Example: 'MWF 8-8:50a' -> {'days': ['M','W','F'], 'start': '8:00', 'end': '8:50'}
    """
    if not meets or meets == "TBA":
        return None
    
    parts = meets.split(" ")
    if len(parts) < 2:
        return None
    
    days_str = parts[0]
    time_str = parts[1]
    
    # Parse days
    days = []
    i = 0
    while i < len(days_str):
        if i + 1 < len(days_str) and days_str[i:i+2] in ["Tu", "Th", "Sa", "Su"]:
            days.append(days_str[i:i+2])
            i += 2
        else:
            days.append(days_str[i])
            i += 1
    
    # Parse time
    time_parts = time_str.replace("a", "").replace("p", "").split("-")
    if len(time_parts) == 2:
        start_time = time_parts[0]
        end_time = time_parts[1]
        
        # Determine AM/PM
        is_pm = "p" in time_str.lower() and "a" not in time_str.lower()
        
        return {
            "days": days,
            "start": start_time,
            "end": end_time,
            "is_pm": is_pm,
            "raw": meets
        }
    
    return None


if __name__ == "__main__":
    print("=" * 50)
    print("MarQue - Fetching all Spring 2026 classes")
    print("=" * 50)
    print()
    
    # Fetch all classes
    classes = fetch_all_classes()
    
    # Save to CSV
    save_to_csv(classes)
    
    # Show summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Total classes with scheduled meeting times: {len(classes)}")
    
    # Count by meeting pattern
    mwf_count = sum(1 for c in classes if "MWF" in c["meets"] or "M W F" in c["meets"])
    tuth_count = sum(1 for c in classes if "TuTh" in c["meets"] or "Tu Th" in c["meets"])
    
    print(f"MWF classes: {mwf_count}")
    print(f"TuTh classes: {tuth_count}")
    
    # Show sample of end times
    print("\nSample class end times:")
    for c in classes[:10]:
        print(f"  {c['code']}: {c['meets']} ({c['enrolled']} students)")