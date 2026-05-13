# TA Analytics Dashboard - Google Cloud Run Deployment Guide

## Overview
This is a Flask-based analytics dashboard for instructors and students, optimized for deployment on **Google Cloud Run**.

## Features
- **Instructor Dashboard**: View class analytics, student scores, pass/fail statistics
- **Student Dashboard**: View personal scores and performance trends
- **CSV Export**: Instructors can download scores as CSV (students cannot)
- **Role-Based Access Control**: Strict separation between instructor and student views
- **Scalable**: Designed for 150+ concurrent users
- **Zero Cost**: Free tier coverage with Google Cloud Run

## Prerequisites
- Google Cloud Account (free tier included)
- GitHub account (for automatic deployment)
- Python 3.11+ (for local development)

---

## Local Development Setup

### 1. Clone the repository
```bash
cd d:\MY\ REVIT\ EXTENSION\TA.extension\web_dashboard
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set environment variables
Create `.env` file in the `web_dashboard` directory:
```
FLASK_ENV=development
SECRET_KEY=your-secret-key-here-change-in-production
DATABASE_URL=sqlite:///ta_dashboard.db
```

### 5. Initialize database
```bash
python -c "from app import create_app; from database import init_db; app = create_app('development'); init_db(app)"
```

### 6. Run locally
```bash
python app.py
```
Visit `http://localhost:5000` in your browser.

---

## Google Cloud Run Deployment

### Recommended Cloud Run Settings

For this dashboard, use these values when creating the service:

- **Service name**: `ta-dashboard`
- **Region**: `us-central1` or the closest region to your students
- **Authentication**: **Allow unauthenticated**
- **Ingress**: All
- **Container port**: `8080`
- **CPU / Memory**: `1 vCPU`, `512 MiB` to start
- **Min instances**: `0` for lowest cost
- **Max instances**: `10` to `20` for a class of 150 students
- **Concurrency**: `80` is a good default

Use app-level login for instructors and students inside Flask. Do not use Cloud Run IAM or IAP for the student login flow.

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable these APIs:
   - Cloud Run API
   - Cloud SQL Admin API (optional, for production database)
   - Cloud Build API

### Step 2: Prepare Cloud SQL (Optional - for production)

If you want to use PostgreSQL instead of SQLite:

1. Create a Cloud SQL PostgreSQL instance
2. Create a database `ta_dashboard`
3. Note your connection name: `PROJECT_ID:REGION:INSTANCE_NAME`
4. Create a user with password

### Step 3: Push to GitHub

1. Create a new GitHub repository
2. Initialize git in your project:
```bash
cd web_dashboard
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/ta-dashboard.git
git branch -M main
git push -u origin main
```

### Step 4: Deploy to Cloud Run

**Option A: Using Google Cloud Console (Easiest)**

1. Go to [Cloud Run](https://console.cloud.google.com/run)
2. Click **Create Service**
3. Select **Continuously deploy new revisions from a source repository**
4. Click **Set up with Cloud Build**
5. Select your GitHub repository
6. Configure build settings:
   - Build type: **Dockerfile**
   - Runtime service account: Create a new service account
7. Set environment variables under "Runtime settings":
   ```
    FLASK_ENV=production
    SECRET_KEY=generate-a-random-key
    DATABASE_URL=postgresql://username:password@/ta_dashboard?unix_socket_dir=/cloudsql/PROJECT_ID:REGION:INSTANCE_NAME
   ```
8. Click **Create**

If you are only testing locally in Cloud Run without Cloud SQL, you can temporarily use SQLite, but that data will not be reliable for production use.

**Option B: Using Google Cloud CLI**

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud run deploy ta-dashboard \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
    --set-env-vars SECRET_KEY=your-secret-key,FLASK_ENV=production,DATABASE_URL=postgresql://username:password@/ta_dashboard?unix_socket_dir=/cloudsql/PROJECT_ID:REGION:INSTANCE_NAME
```

### Step 5: Set Up Custom Domain (Optional)

1. In Cloud Run console, select your service
2. Click **Manage Custom Domains**
3. Add your custom domain and follow DNS verification steps

---

## Production Configuration

### Database
For production with 150+ students, use **Cloud SQL PostgreSQL**:

1. Update `DATABASE_URL` environment variable:
```
DATABASE_URL=postgresql://username:password@/dbname?unix_socket_dir=/cloudsql/PROJECT_ID:REGION:INSTANCE_NAME
```

2. Add Cloud SQL connector in your Cloud Run service:
   - Go to **Connections** in Cloud Run settings
   - Select the Cloud SQL instance

3. In Cloud Run, keep the app unauthenticated and let Flask handle roles, scores, and CSV permissions.

### Security
1. **Change SECRET_KEY** to a strong random value
2. **Enable HTTPS** (automatic on Cloud Run)
3. **Set SESSION_COOKIE_SECURE=True** (already configured for production)
4. **Use environment variables** for sensitive data

### Monitoring
1. Go to **Cloud Run** > **Select your service** > **Logs**
2. View real-time logs and errors
3. Set up alerts in **Cloud Monitoring**

---

## Integration with Revit Extension

### Submitting Scores from Revit

Modify your Batch Check script to upload scores to the dashboard:

```python
import requests
import json
from datetime import datetime

def submit_scores_to_dashboard(scores_data, student_id, assignment_id):
    """
    Submit scores to the TA Dashboard
    
    Args:
        scores_data: Dict with keys:
            - overall_score: float (0-100)
            - rules_passed: int
            - rules_failed: int
            - detailed_scores: dict (optional)
        student_id: Student ID (use email or student number)
        assignment_id: Assignment ID from dashboard
    """
    
    # Your Cloud Run URL
    DASHBOARD_URL = "https://ta-dashboard-xxxxx.run.app"
    
    # Instructor's API credentials (set up in dashboard)
    INSTRUCTOR_USERNAME = "instructor@example.com"
    INSTRUCTOR_PASSWORD = "secure_password"
    
    try:
        # 1. Login to get session
        session = requests.Session()
        login_response = session.post(
            f"{DASHBOARD_URL}/api/auth/login",
            json={
                "username": INSTRUCTOR_USERNAME,
                "password": INSTRUCTOR_PASSWORD
            }
        )
        
        if login_response.status_code != 200:
            raise Exception("Failed to authenticate with dashboard")
        
        # 2. Submit scores
        submit_data = {
            "student_id": student_id,
            "assignment_id": assignment_id,
            "overall_score": scores_data["overall_score"],
            "rules_passed": scores_data["rules_passed"],
            "rules_failed": scores_data["rules_failed"],
            "total_rules_checked": scores_data["rules_passed"] + scores_data["rules_failed"],
            "detailed_scores": scores_data.get("detailed_scores", {})
        }
        
        submit_response = session.post(
            f"{DASHBOARD_URL}/api/scores/submit",
            json=submit_data
        )
        
        if submit_response.status_code in [200, 201]:
            print(f"✓ Scores submitted successfully for student {student_id}")
            return True
        else:
            print(f"✗ Failed to submit scores: {submit_response.text}")
            return False
    
    except Exception as e:
        print(f"✗ Error submitting scores: {str(e)}")
        return False


# Example usage in your Batch Check script:
# scores = {
#     "overall_score": 85.5,
#     "rules_passed": 17,
#     "rules_failed": 3,
#     "detailed_scores": {
#         "wall_naming": {"passed": 5, "failed": 0},
#         "door_naming": {"passed": 4, "failed": 1},
#         ...
#     }
# }
# submit_scores_to_dashboard(scores, "student@example.com", 1)
```

### Setting Up Student Accounts
1. Go to `/register` page on your dashboard
2. Create accounts for all students with role = "Student"
3. Share login credentials with students

### Setting Up Instructor Account
1. Go to `/register` page
2. Create account with role = "Instructor"
3. Use this account to create assignments and upload scores

---

## API Endpoints Reference

### Authentication
- `POST /api/auth/login` - Login user
- `POST /api/auth/register` - Register new user
- `POST /api/auth/logout` - Logout user
- `GET /api/auth/me` - Get current user info

### Instructor Endpoints (Instructor-only)
- `GET /api/assignments` - Get instructor's assignments
- `POST /api/assignments` - Create new assignment
- `POST /api/scores/submit` - Submit student score
- `GET /api/assignments/<id>/scores` - Get all scores for assignment
- `GET /api/assignments/<id>/csv-export` - Export scores as CSV
- `GET /api/class-stats/<id>` - Get class statistics

### Student Endpoints (Student-only)
- `GET /api/student/scores` - Get all personal scores
- `GET /api/student/scores/<id>` - Get score for specific assignment
- `GET /api/student/statistics` - Get personal statistics

### Health Check
- `GET /api/health` - Check if service is running

---

## Troubleshooting

### 502 Bad Gateway Error
- Check Cloud Run logs: `gcloud run logs read ta-dashboard --limit=100`
- Verify environment variables are set
- Ensure Dockerfile port matches (8080)

### Database Not Persisting
- SQLite works locally but not in Cloud Run (files are ephemeral)
- Solution: Use Cloud SQL PostgreSQL for production

### Students Can't Access Dashboard
- Verify Cloud Run service allows unauthenticated traffic
- Check firewall rules if using VPC

### Chart.js Not Loading
- Ensure CDN links in templates are accessible
- Check browser console for CORS errors

### CSV Export Not Working
- Verify instructor role is set correctly
- Check API response: `GET /api/assignments/<id>/csv-export`

---

## Monitoring and Maintenance

### View Logs
```bash
gcloud run logs read ta-dashboard --limit=50
```

### Update Code
Simply push to GitHub and Cloud Build will automatically redeploy:
```bash
git add .
git commit -m "Your changes"
git push origin main
```

### Scale Settings
1. Go to **Cloud Run** > **Select service** > **Edit and deploy new revision**
2. Under "Container settings":
   - **Memory**: 256 MB (default, sufficient for this app)
   - **CPU**: 1
   - **Timeout**: 300 seconds
   - **Max instances**: 100 (auto-scales to handle load)

### Backup Database
For PostgreSQL:
```bash
gcloud sql backups create --instance=INSTANCE_NAME
```

---

## Cost Estimation

For 150 students with typical usage:

| Resource | Monthly Cost |
|----------|------------|
| Cloud Run | $0-2 (free tier + compute) |
| Cloud SQL PostgreSQL (optional) | $0-10 |
| Storage | $0 (free tier) |
| **Total** | **$0-12/month** |

The free tier covers:
- 2M Cloud Run requests/month
- 25 GB Cloud SQL storage (if used)
- Automatic scaling up to 100 concurrent instances

---

## Support and Resources

- [Google Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy Documentation](https://www.sqlalchemy.org/)
- [Chart.js Documentation](https://www.chartjs.org/)

---

## License
This project is part of the TA Revit Extension project.
