# Integration Helper - How to Connect Revit Extension to Dashboard

This file shows examples of how to integrate your existing Batch Check script with the TA Analytics Dashboard.

## Prerequisites
- Your dashboard deployed on Google Cloud Run (URL like: https://ta-dashboard-abc123.run.app)
- Instructor account created in the dashboard
- Student accounts created for each student

## Method 1: Simple Integration (Recommended)

Add this to your Batch Check script:

```python
import requests
import json
from datetime import datetime

class DashboardUploader:
    """Helper class to upload scores to TA Dashboard"""
    
    def __init__(self, dashboard_url, instructor_username, instructor_password):
        self.dashboard_url = dashboard_url
        self.instructor_username = instructor_username
        self.instructor_password = instructor_password
        self.session = None
        self.authenticated = False
    
    def authenticate(self):
        """Login to dashboard"""
        try:
            self.session = requests.Session()
            response = self.session.post(
                f"{self.dashboard_url}/api/auth/login",
                json={
                    "username": self.instructor_username,
                    "password": self.instructor_password
                }
            )
            
            if response.status_code == 200:
                self.authenticated = True
                return True
            else:
                print(f"❌ Authentication failed: {response.text}")
                return False
        
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def submit_score(self, student_id, assignment_id, overall_score, rules_passed, 
                    rules_failed, detailed_scores=None):
        """
        Submit a student's score to the dashboard
        
        Args:
            student_id: Student email or username (must exist in dashboard)
            assignment_id: Assignment ID (created in instructor dashboard)
            overall_score: Score as percentage (0-100)
            rules_passed: Number of rules that passed
            rules_failed: Number of rules that failed
            detailed_scores: Optional dict with breakdown by rule category
        
        Returns:
            True if successful, False otherwise
        """
        
        if not self.authenticated:
            if not self.authenticate():
                return False
        
        try:
            payload = {
                "student_id": student_id,
                "assignment_id": assignment_id,
                "overall_score": overall_score,
                "rules_passed": rules_passed,
                "rules_failed": rules_failed,
                "total_rules_checked": rules_passed + rules_failed,
                "detailed_scores": detailed_scores or {}
            }
            
            response = self.session.post(
                f"{self.dashboard_url}/api/scores/submit",
                json=payload
            )
            
            if response.status_code in [200, 201]:
                print(f"✅ Score submitted for {student_id}")
                return True
            else:
                print(f"❌ Failed to submit score: {response.text}")
                return False
        
        except Exception as e:
            print(f"❌ Error submitting score: {e}")
            return False


# Usage Example
if __name__ == "__main__":
    # Initialize uploader
    uploader = DashboardUploader(
        dashboard_url="https://ta-dashboard-abc123.run.app",  # ← Change this!
        instructor_username="instructor@example.com",  # ← Your instructor account
        instructor_password="your_password"  # ← Your password
    )
    
    # Example score submission
    detailed = {
        "wall_naming": {"passed": 5, "failed": 0},
        "door_naming": {"passed": 4, "failed": 1},
        "floor_naming": {"passed": 3, "failed": 0}
    }
    
    uploader.submit_score(
        student_id="student@example.com",  # Student must exist in dashboard
        assignment_id=1,  # Assignment ID from dashboard
        overall_score=85.5,
        rules_passed=12,
        rules_failed=1,
        detailed_scores=detailed
    )
```

## Method 2: Integrate with CSV Report Generation

If you're already generating CSV reports in your Batch Check, add dashboard upload:

```python
def generate_and_upload_report(scores_list, assignment_id, uploader):
    """
    Generate CSV report AND upload to dashboard
    
    Args:
        scores_list: List of dicts with keys:
            - student_id
            - student_name
            - overall_score
            - rules_passed
            - rules_failed
            - detailed_scores (optional)
        assignment_id: Assignment ID in dashboard
        uploader: DashboardUploader instance
    """
    
    import csv
    from datetime import datetime
    
    # Generate CSV file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"batch_check_{timestamp}.csv"
    
    with open(filename, 'w', newline='') as csvfile:
        fieldnames = ['Student ID', 'Student Name', 'Score', 'Passed', 'Failed', 'Timestamp']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        # Upload each score to dashboard AND write to CSV
        for score in scores_list:
            writer.writerow({
                'Student ID': score['student_id'],
                'Student Name': score['student_name'],
                'Score': score['overall_score'],
                'Passed': score['rules_passed'],
                'Failed': score['rules_failed'],
                'Timestamp': datetime.now().isoformat()
            })
            
            # Upload to dashboard
            uploader.submit_score(
                student_id=score['student_id'],
                assignment_id=assignment_id,
                overall_score=score['overall_score'],
                rules_passed=score['rules_passed'],
                rules_failed=score['rules_failed'],
                detailed_scores=score.get('detailed_scores')
            )
    
    print(f"✅ Report saved to: {filename}")
    print(f"✅ Scores uploaded to dashboard")
```

## Method 3: Batch Upload from Existing CSV

If you already have CSV files with scores, import them:

```python
def upload_csv_to_dashboard(csv_file, assignment_id, uploader):
    """Upload scores from existing CSV file to dashboard"""
    
    import csv
    
    try:
        with open(csv_file, 'r') as f:
            reader = csv.DictReader(f)
            count = 0
            
            for row in reader:
                # Assuming CSV has these columns
                uploader.submit_score(
                    student_id=row['Email'],  # or row['StudentID']
                    assignment_id=assignment_id,
                    overall_score=float(row['Score']),
                    rules_passed=int(row['RulesPassed']),
                    rules_failed=int(row['RulesFailed'])
                )
                count += 1
        
        print(f"✅ Uploaded {count} scores from {csv_file}")
    
    except Exception as e:
        print(f"❌ Error importing CSV: {e}")
```

---

## Integration Checklist

- [ ] Dashboard deployed on Google Cloud Run
- [ ] Instructor account created in dashboard
- [ ] All 150 student accounts created in dashboard
- [ ] Student usernames match your records (email or ID)
- [ ] Assignment created in instructor dashboard
- [ ] Assignment ID noted (e.g., 1, 2, 3, etc.)
- [ ] `requests` library installed: `pip install requests`
- [ ] Dashboard URL copied to your script
- [ ] Instructor credentials saved securely (use environment variables!)
- [ ] Test with 1-2 students first before batch upload

---

## Security Notes

**❌ DO NOT:**
```python
# Bad - password hardcoded
uploader = DashboardUploader(
    dashboard_url="https://...",
    instructor_username="admin@example.com",
    instructor_password="MyPassword123"  # ← Exposed!
)
```

**✅ DO THIS:**
```python
import os
from dotenv import load_dotenv

load_dotenv()  # Load from .env file

uploader = DashboardUploader(
    dashboard_url=os.getenv("DASHBOARD_URL"),
    instructor_username=os.getenv("DASHBOARD_USERNAME"),
    instructor_password=os.getenv("DASHBOARD_PASSWORD")
)
```

Create `.env` file (not in version control):
```
DASHBOARD_URL=https://ta-dashboard-abc123.run.app
DASHBOARD_USERNAME=instructor@example.com
DASHBOARD_PASSWORD=secure_password_here
```

---

## Error Handling

```python
# Authenticate once at startup
if not uploader.authenticate():
    print("Cannot connect to dashboard. Check URL and credentials.")
    exit(1)

# Submit scores for each student
success_count = 0
failed_count = 0

for student in students:
    if uploader.submit_score(...):
        success_count += 1
    else:
        failed_count += 1

print(f"\n📊 Summary:")
print(f"   ✅ Successfully uploaded: {success_count}")
print(f"   ❌ Failed uploads: {failed_count}")

if failed_count > 0:
    print("\n⚠️  Some scores failed. Check internet connection and try again.")
```

---

## Testing

1. **Test with one student first:**
```python
uploader.submit_score(
    student_id="test@example.com",
    assignment_id=1,
    overall_score=90,
    rules_passed=10,
    rules_failed=0
)
```

2. **Check dashboard:** Login as instructor, select assignment, verify score appears

3. **Check student view:** Login as student, verify they see their score

4. **Once verified:** Roll out to all 150 students

---

## Dashboard Field Mapping

When uploading, make sure your data maps correctly:

| Revit Extension | Dashboard Field | Type | Example |
|---|---|---|---|
| Student Email/ID | student_id | string | "student@example.com" |
| Assignment Name | assignment_id | integer | 1 |
| Overall Score % | overall_score | float | 85.5 |
| # Rules Passed | rules_passed | int | 17 |
| # Rules Failed | rules_failed | int | 3 |
| Rules Breakdown | detailed_scores | dict | {"wall": {"p": 5, "f": 0}} |

---

## Example: Full Integration

Here's a complete example for your Batch Check script:

```python
# In TA.tab/Tools.panel/Batch Check.pushbutton/script.py

import requests
from datetime import datetime

# At the top of your script
DASHBOARD_URL = "https://ta-dashboard-abc123.run.app"
INSTRUCTOR_USERNAME = "instructor@example.com"
INSTRUCTOR_PASSWORD = "your_password"

def upload_batch_results(results, assignment_id):
    """Upload all batch check results to dashboard"""
    
    session = requests.Session()
    
    # Login
    login = session.post(
        f"{DASHBOARD_URL}/api/auth/login",
        json={"username": INSTRUCTOR_USERNAME, "password": INSTRUCTOR_PASSWORD}
    )
    
    if login.status_code != 200:
        print("Failed to connect to dashboard")
        return
    
    # Submit each result
    for result in results:
        session.post(
            f"{DASHBOARD_URL}/api/scores/submit",
            json={
                "student_id": result['email'],
                "assignment_id": assignment_id,
                "overall_score": result['score'],
                "rules_passed": result['passed'],
                "rules_failed": result['failed']
            }
        )
    
    print(f"✅ Uploaded {len(results)} scores to dashboard")


# In your batch check function, after calculating scores:
# upload_batch_results(batch_results, assignment_id=1)
```

---

That's it! You now have a complete integration pathway.
