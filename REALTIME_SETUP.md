# 🌍 Real-Time AI Disaster Predictor - Complete Setup Guide

## 🎯 Overview

This is a **production-ready real-time disaster prediction system** that uses:
- ✅ **Live Weather Data** from OpenWeatherMap API
- ✅ **Real Earthquake Data** from USGS API
- ✅ **AI Risk Scoring Algorithm**
- ✅ **FastAPI Backend** (Python)
- ✅ **Modern Frontend** (HTML/JS/Tailwind)
- ✅ **SQLite Database** (upgradeable to DynamoDB)
- ✅ **No Duplicate Users** (email validation)
- ✅ **Secure Password Hashing**
- ✅ **Auto-refresh** every 5 minutes

---

## 📋 Prerequisites

### Required:
- **Python 3.8+** - [Download](https://www.python.org/downloads/)
- **OpenWeatherMap API Key** (FREE) - [Get it here](https://openweathermap.org/api)

### Optional:
- **Node.js** (for live-server) - [Download](https://nodejs.org/)
- **AWS Account** (for deployment)

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Get Your FREE API Key

1. Go to https://openweathermap.org/api
2. Click "Sign Up" (it's FREE!)
3. Verify your email
4. Go to "API keys" section
5. Copy your API key

### Step 2: Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 3: Configure API Key

Open `backend/main.py` and replace line 37:

```python
OPENWEATHER_API_KEY = "YOUR_API_KEY_HERE"  # Replace with your actual key
```

### Step 4: Start Backend Server

```bash
cd backend
python main.py
```

You should see:
```
🌍 Starting AI Disaster Predictor API...
📡 Real-time data from OpenWeatherMap & USGS
🚀 Server will run on http://localhost:8000
📖 API docs: http://localhost:8000/docs
```

### Step 5: Open Frontend

Simply open `frontend-realtime/index.html` in your browser!

Or use live-server:
```bash
cd frontend-realtime
npx live-server
```

---

## 🧪 Testing the Application

### Test 1: Register a User

1. Open http://localhost:8000 (or your frontend URL)
2. Fill in registration form:
   - Name: John Doe
   - Email: john@example.com
   - Password: test123
3. Click "Register Now"

### Test 2: Get Real-Time Analysis

**Try these locations for different disaster types:**

#### High Flood Risk:
- City: **Mumbai** or **Chennai**
- Or GPS: `19.0760, 72.8777` (Mumbai)

#### Earthquake Risk:
- City: **Tokyo** or **San Francisco**
- Or GPS: `35.6762, 139.6503` (Tokyo)

#### Heatwave Risk:
- City: **Phoenix** or **Dubai**
- Or GPS: `33.4484, -112.0740` (Phoenix)

#### Storm Risk:
- City: **Miami** during hurricane season
- Or GPS: `25.7617, -80.1918` (Miami)

### Test 3: Auto-Refresh

The app automatically refreshes data every 5 minutes. You can also click "Refresh Data" button.

---

## 📡 API Endpoints

### 1. Health Check
```http
GET http://localhost:8000/
```

Response:
```json
{
  "status": "online",
  "service": "AI Disaster Predictor",
  "version": "2.0.0",
  "features": ["real-time weather", "earthquake detection", "AI risk scoring"]
}
```

### 2. Register User
```http
POST http://localhost:8000/api/register
Content-Type: application/json

{
  "full_name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890",
  "password": "secure123"
}
```

### 3. Analyze Location (Real-Time)
```http
POST http://localhost:8000/api/analyze
Content-Type: application/json

{
  "user_id": "user_abc123",
  "city": "Mumbai",
  "latitude": 19.0760,
  "longitude": 72.8777
}
```

Response:
```json
{
  "analysis_id": "analysis_xyz789",
  "disaster_type": "Flood",
  "risk_level": "High",
  "risk_score": 75.0,
  "confidence": 85,
  "temperature": 32.5,
  "humidity": 85,
  "wind_speed": 12.5,
  "rainfall": 45.2,
  "earthquake_nearby": false,
  "tips": [
    "🚨 HIGH RISK ALERT: Take immediate action!",
    "🚨 Move to higher ground immediately",
    "💧 Store drinking water and non-perishable food",
    ...
  ],
  "last_update": "2025-10-16T18:30:00",
  "weather_description": "heavy intensity rain"
}
```

### 4. Get User History
```http
GET http://localhost:8000/api/history/{user_id}?limit=10
```

---

## 🧠 How the AI Risk Scoring Works

### Algorithm Logic:

```python
# Flood Risk Calculation
if rainfall > 50mm:
    flood_risk = 85%
elif rainfall > 20mm:
    flood_risk = 60%

# Cyclone/Storm Risk
if wind_speed > 25 m/s (90 km/h):
    cyclone_risk = 80%

# Heatwave Risk
if temperature > 40°C:
    heatwave_risk = 85%

# Earthquake Risk
if magnitude >= 6.0 within 500km:
    earthquake_risk = 90%

# Final Risk = Highest Individual Risk
```

### Risk Levels:
- **High (70-100%)**: Immediate action required
- **Medium (40-69%)**: Be prepared
- **Low (0-39%)**: Monitor situation

---

## 🗄️ Database Schema

### Users Table:
```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP
)
```

### Risk Analyses Table:
```sql
CREATE TABLE risk_analyses (
    analysis_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    location_name TEXT,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    disaster_type TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    risk_score REAL NOT NULL,
    confidence REAL NOT NULL,
    weather_data TEXT,
    seismic_data TEXT,
    tips TEXT,
    created_at TIMESTAMP
)
```

---

## 🔒 Security Features

✅ **Password Hashing**: SHA-256 encryption
✅ **Unique Email Validation**: No duplicate accounts
✅ **CORS Protection**: Configurable origins
✅ **Input Validation**: Pydantic models
✅ **SQL Injection Protection**: Parameterized queries

---

## 🌐 Deployment Options

### Option 1: AWS (Recommended)

#### Backend (AWS Lambda + API Gateway):
```bash
# Install Serverless Framework
npm install -g serverless

# Deploy
cd backend
serverless deploy
```

#### Frontend (AWS Amplify):
```bash
# Install Amplify CLI
npm install -g @aws-amplify/cli

# Initialize
amplify init

# Deploy
amplify publish
```

### Option 2: Heroku

#### Backend:
```bash
# Create Procfile
echo "web: uvicorn main:app --host 0.0.0.0 --port $PORT" > Procfile

# Deploy
heroku create disaster-predictor-api
git push heroku main
```

#### Frontend:
Deploy to Netlify or Vercel (drag & drop `frontend-realtime` folder)

### Option 3: Docker

```dockerfile
# Dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t disaster-predictor .
docker run -p 8000:8000 disaster-predictor
```

---

## 📊 API Rate Limits

### OpenWeatherMap (Free Tier):
- **60 calls/minute**
- **1,000,000 calls/month**
- More than enough for testing!

### USGS Earthquake API:
- **No rate limit**
- Public data, free forever

---

## 🔧 Troubleshooting

### Problem: "Unable to fetch weather data"

**Solution:**
1. Check if API key is correct in `main.py`
2. Verify API key is activated (takes 10 minutes after signup)
3. Check internet connection
4. Test API directly: `https://api.openweathermap.org/data/2.5/weather?q=London&appid=YOUR_KEY`

### Problem: "Cannot connect to backend"

**Solution:**
1. Ensure backend is running: `python main.py`
2. Check if port 8000 is free
3. Update `API_BASE_URL` in `app.js` if using different port

### Problem: "CORS error"

**Solution:**
Update CORS settings in `main.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "your-frontend-url"],
    ...
)
```

---

## 🎨 Customization

### Change Auto-Refresh Interval:

In `app.js`, line 250:
```javascript
// Change from 5 minutes to 10 minutes
autoRefreshInterval = setInterval(() => {
    analyzeLocation(locationData);
}, 10 * 60 * 1000);  // 10 minutes
```

### Add More Disaster Types:

In `main.py`, add to `calculate_risk_score()`:
```python
# Wildfire risk
if temp > 35 and humidity < 30:
    risk_factors['wildfire'] = 70
```

### Upgrade to DynamoDB:

Replace SQLite with DynamoDB:
```python
import boto3

dynamodb = boto3.resource('dynamodb')
users_table = dynamodb.Table('DisasterUsers')
```

---

## 📈 Future Enhancements

- [ ] WebSocket for real-time push notifications
- [ ] SMS/Email alerts using Twilio/SendGrid
- [ ] Machine Learning model for better predictions
- [ ] Historical disaster data visualization
- [ ] Mobile app (React Native)
- [ ] Multi-language support
- [ ] Social media integration
- [ ] Community reporting features

---

## 📞 Support

### Documentation:
- FastAPI Docs: http://localhost:8000/docs
- OpenWeather API: https://openweathermap.org/api
- USGS API: https://earthquake.usgs.gov/fdsnws/event/1/

### Common Issues:
Check the troubleshooting section above or open an issue.

---

## 📄 License

MIT License - Free to use for personal and commercial projects

---

## 🎉 You're All Set!

Your real-time disaster predictor is ready to save lives! 🌍

**Start the backend, open the frontend, and get real-time disaster alerts!**

```bash
# Terminal 1: Backend
cd backend
python main.py

# Terminal 2: Frontend (optional)
cd frontend-realtime
npx live-server
```

Then open: **http://localhost:8080** (or just open index.html)

---

**Made with ❤️ for disaster preparedness and safety**
