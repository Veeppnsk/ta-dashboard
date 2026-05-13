# TA Analytics Dashboard - Quick Start Guide

## What This Is
A complete web application for:
- **Instructors**: View class analytics, upload student scores, download CSV reports
- **Students**: Check their own scores and track performance trends
- **150+ concurrent users**: Scalable on Google Cloud Run (free tier)

## Quick Start (5 minutes)

### 1. Local Testing
```bash
cd web_dashboard
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Visit `http://localhost:5000`

**Test Account:**
- Register as Instructor or Student
- Instructor: Can upload scores
- Student: Can only see their own scores

### 2. Deploy to Google Cloud Run (Free)

1. Create GitHub account (if you don't have one)
2. Push this folder to GitHub
3. Go to [Google Cloud Console](https://console.cloud.google.com)
4. Create new project
5. Enable Cloud Run API
6. Click **Create Service**
7. Select **Deploy from source repository** > **GitHub**
8. Select this repository
9. Docker: Dockerfile is already configured
10. Add env variables:
    - `SECRET_KEY=generate-random-key-here`
    - `FLASK_ENV=production`
11. Click **Create**
12. Your dashboard is live in ~5 minutes!

---

## How to Integrate with Your Revit Extension

### Step 1: Get Your Dashboard URL
After deployment on Cloud Run, you'll get a URL like:
`https://ta-dashboard-abc123.run.app`

### Step 2: Create Accounts
1. Go to `/register` on your dashboard
2. Create 1 **Instructor** account
3. Create accounts for all 150 students (username can be their email or ID)

### Step 3: Modify Your Batch Check Script

In `TA.tab/Tools.panel/Batch Check.pushbutton/script.py`, add this function:

```python
import requests

def upload_scores_to_dashboard(dashboard_url, scores):
    """
    Send scores to the TA Dashboard
    
    scores dict should have:
    {
        "student_id": "student@example.com",  # Must match student username in dashboard
        "assignment_id": 1,  # Get from instructor
        "overall_score": 85.5,
        "rules_passed": 17,
        "rules_failed": 3
    }
    """
    try:
        # Create session and login as instructor
        session = requests.Session()
        
        # Login (instructor credentials you created)
        login = session.post(
            f"{dashboard_url}/api/auth/login",
            json={"username": "instructor@example.com", "password": "your_password"}
        )
        
        if login.status_code != 200:
            print("Failed to login to dashboard")
            return False
        
        # Submit score
        response = session.post(
            f"{dashboard_url}/api/scores/submit",
            json=scores
        )
        
        return response.status_code in [200, 201]
    
    except Exception as e:
        print(f"Error uploading to dashboard: {e}")
        return False
```

### Step 4: Call from Your Batch Check

After calculating scores, add:
```python
scores_data = {
    "student_id": student_username,  # e.g., student email
    "assignment_id": 1,  # Will be provided by instructor
    "overall_score": calculated_score,
    "rules_passed": num_passed,
    "rules_failed": num_failed
}
upload_scores_to_dashboard("https://your-dashboard-url.run.app", scores_data)
```

---

## File Structure

```
web_dashboard/
├── app.py                    # Flask application
├── config.py                 # Configuration (dev/prod)
├── database.py               # Database models
├── auth.py                   # Login/register endpoints
├── routes.py                 # API endpoints for scores
├── main.py                   # Page routes
├── requirements.txt          # Python dependencies
├── Dockerfile                # Container configuration
├── DEPLOYMENT.md             # Full deployment guide
│
├── templates/
│   ├── login.html           # Login page
│   ├── register.html        # Registration page
│   ├── instructor_dashboard.html  # Instructor analytics
│   └── student_dashboard.html     # Student personal view
│
└── static/
    └── (CSS/JS will go here if needed)
```

---

## Key Features

### 🔐 Security
- ✅ Password hashing (bcrypt)
- ✅ Role-based access (Instructor vs Student)
- ✅ CSV export only for instructors
- ✅ Students can only see their own scores
- ✅ HTTPS on Google Cloud Run

### 📊 Dashboards
- **Instructor**: Class average, score distribution, pass/fail breakdown, student table
- **Student**: Personal average, highest/lowest scores, trend chart

### 📥 CSV Export
- Instructors can download all scores as CSV
- Ready to open in Excel/Google Sheets
- Not accessible to students

### 🎯 Analytics
- Score trends over time
- Pass/fail statistics
- Class performance comparison
- Individual score tracking

---

## Environment Variables

Create `.env` file for local development:
```
FLASK_ENV=development
SECRET_KEY=change-this-to-random-key-in-production
DATABASE_URL=sqlite:///ta_dashboard.db
PORT=5000
```

For Cloud Run, set these in the service settings:
```
FLASK_ENV=production
SECRET_KEY=your-secure-random-key
DATABASE_URL=sqlite:///ta_dashboard.db  # Or PostgreSQL for production
```

---

## Database Schema

### Users Table
```
id, username, email, password_hash, role (instructor/student), full_name, created_at, last_login
```

### Assignments Table
```
id, name, description, instructor_id, rule_set_json, created_at, due_date, is_active
```

### StudentScores Table
```
id, student_id, assignment_id, overall_score, rules_passed, rules_failed, 
total_rules_checked, detailed_scores (JSON), submission_timestamp
```

---

## Estimated Costs

| Component | Free Tier | Cost |
|-----------|-----------|------|
| Cloud Run | 2M requests/month | $0 |
| Storage | 5 GB | $0 |
| Database (SQLite) | Included | $0 |
| **Total for 150 students** | **Yes** | **$0** |

Upgrade to PostgreSQL if you need more than a few GB of data:
- Cloud SQL PostgreSQL: ~$10/month

---

## Common Questions

**Q: Can students see other students' scores?**
A: No. Students can only see their own scores. This is enforced on the server side.

**Q: Where is the data stored?**
A: By default, SQLite (file-based). For production, recommend Cloud SQL PostgreSQL.

**Q: How many students can use it simultaneously?**
A: Cloud Run scales automatically. With free tier, handles 150+ concurrent users easily.

**Q: Can I upload historical scores?**
A: Yes, through the API. Or contact support for a bulk import tool.

**Q: What if I forget the instructor password?**
A: You'll need to manually update the database or redeploy. Consider using Cloud IAM for access control.

**Q: Can I customize colors/branding?**
A: Yes! Edit the CSS variables in the HTML template files.

---

## Next Steps

1. **Deploy to Cloud Run** (steps above)
2. **Create instructor account**
3. **Register student accounts**
4. **Modify your Batch Check script** to send scores
5. **Test with a sample assignment**
6. **Celebrate! 🎉**

---

## Support

For issues:
1. Check Cloud Run logs: `gcloud run logs read ta-dashboard --limit=100`
2. Review DEPLOYMENT.md for troubleshooting
3. Check browser console (F12) for frontend errors

Enjoy your analytics dashboard!
