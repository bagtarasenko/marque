"""
MarQue - Crowd Prediction Engine
Predicts busy times at AMU based on class end times
"""

import csv
from collections import defaultdict

def load_classes(filename="data/all_classes.csv"):
    """Load classes from CSV."""
    with open(filename, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_end_time(meets):
    """
    Extract end times from meeting string.
    Returns list of (day, end_time, is_pm) tuples.
    
    Example: 'MWF 8-8:50a' -> [('M', '8:50', False), ('W', '8:50', False), ('F', '8:50', False)]
    """
    if not meets or meets == "TBA" or "No Meeting" in meets:
        return []
    
    results = []
    
    # Handle multiple meeting patterns (e.g., 'MWF 8-8:50a; F 2-3p')
    patterns = meets.split("; ")
    
    for pattern in patterns:
        parts = pattern.strip().split(" ")
        if len(parts) < 2:
            continue
        
        days_str = parts[0]
        time_str = parts[1]
        
        # Parse days
        days = []
        i = 0
        while i < len(days_str):
            if i + 1 < len(days_str) and days_str[i:i+2] in ["Th"]:
                days.append(days_str[i:i+2])
                i += 2
            elif days_str[i] == "T" and (i + 1 >= len(days_str) or days_str[i+1] != "h"):
                days.append("T")
                i += 1
            elif days_str[i] in ["M", "W", "F", "S"]:
                days.append(days_str[i])
                i += 1
            else:
                i += 1
        
        # Parse end time
        is_pm = "p" in time_str.lower()
        time_str_clean = time_str.replace("a", "").replace("p", "")
        
        if "-" in time_str_clean:
            end_time = time_str_clean.split("-")[1]
            
            # Normalize time format
            if ":" not in end_time:
                end_time = end_time + ":00"
            
            for day in days:
                results.append((day, end_time, is_pm))
    
    return results


def build_surge_map(classes):
    """
    Build a map of when students are released.
    Returns dict: {day: {end_time: total_students}}
    """
    surge_map = {
        "M": defaultdict(int),
        "T": defaultdict(int),
        "W": defaultdict(int),
        "Th": defaultdict(int),
        "F": defaultdict(int)
    }
    
    for course in classes:
        meets = course.get("meets", "")
        enrolled = int(course.get("enrolled", 0) or 0)
        
        end_times = parse_end_time(meets)
        
        for day, end_time, is_pm in end_times:
            if day in surge_map:
                # Convert to 24hr for sorting
                hour = int(end_time.split(":")[0])
                minute = end_time.split(":")[1] if ":" in end_time else "00"
                
                if is_pm and hour != 12:
                    hour += 12
                elif not is_pm and hour == 12:
                    hour = 0
                
                time_key = f"{hour:02d}:{minute}"
                surge_map[day][time_key] += enrolled
    
    return surge_map


def predict_busy_times(surge_map, day, delay_minutes=10):
    """
    Predict when AMU will be busy based on class releases.
    
    Args:
        surge_map: Output from build_surge_map()
        day: 'M', 'T', 'W', 'Th', or 'F'
        delay_minutes: How long after class ends students arrive (default 10)
    
    Returns:
        List of (arrival_time, student_count) sorted by busyness
    """
    if day not in surge_map:
        return []
    
    arrivals = []
    
    for end_time, count in surge_map[day].items():
        # Calculate arrival time (end_time + delay)
        hour, minute = map(int, end_time.split(":"))
        minute += delay_minutes
        if minute >= 60:
            hour += 1
            minute -= 60
        
        arrival_time = f"{hour:02d}:{minute:02d}"
        arrivals.append((arrival_time, count))
    
    # Sort by student count (busiest first)
    arrivals.sort(key=lambda x: x[1], reverse=True)
    
    return arrivals


def format_time_12hr(time_24hr):
    """Convert 24hr time to 12hr format."""
    hour, minute = map(int, time_24hr.split(":"))
    
    if hour == 0:
        return f"12:{minute:02d}am"
    elif hour < 12:
        return f"{hour}:{minute:02d}am"
    elif hour == 12:
        return f"12:{minute:02d}pm"
    else:
        return f"{hour-12}:{minute:02d}pm"


if __name__ == "__main__":
    print("=" * 50)
    print("MarQue - Crowd Prediction")
    print("=" * 50)
    print()
    
    # Load data
    classes = load_classes()
    print(f"Loaded {len(classes)} classes")
    
    # Build surge map
    surge_map = build_surge_map(classes)
    
    # Show predictions for each day
    days = [("M", "Monday"), ("T", "Tuesday"), ("W", "Wednesday"), ("Th", "Thursday"), ("F", "Friday")]
    
    for day_code, day_name in days:
        print(f"\n{day_name.upper()}")
        print("-" * 30)
        
        predictions = predict_busy_times(surge_map, day_code)
        
        if predictions:
            print("Peak times (busiest first):")
            for time, count in predictions[:5]:
                print(f"  {format_time_12hr(time)}: ~{count} students released")
            
            print("\nQuiet times (least busy):")
            for time, count in predictions[-3:]:
                print(f"  {format_time_12hr(time)}: ~{count} students released")
        else:
            print("  No data")