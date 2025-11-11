"""
Real-Time AI Disaster Predictor - FastAPI Backend
Integrates with OpenWeatherMap and USGS for live disaster detection
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
import requests
import hashlib
import secrets
from datetime import datetime, timedelta
import sqlite3
import json
from contextlib import contextmanager

app = FastAPI(
    title="AI Disaster Predictor API",
    description="Real-time disaster prediction using live weather and seismic data",
    version="2.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== CONFIGURATION ====================

# API Keys (Replace with your actual keys)
OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_API_KEY"  # Get from https://openweathermap.org/api
USGS_EARTHQUAKE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
OPENWEATHER_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

# Database
DATABASE_PATH = "disaster_predictor.db"

# ==================== DATABASE SETUP ====================

def init_database():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Risk analyses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS risk_analyses (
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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    """)
    
    conn.commit()
    conn.close()

@contextmanager
def get_db():
    """Database connection context manager"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# Initialize database on startup
init_database()

# ==================== MODELS ====================

class UserRegister(BaseModel):
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    password: str
    
    @validator('full_name')
    def validate_name(cls, v):
        if not v or len(v.strip()) < 2:
            raise ValueError('Name must be at least 2 characters')
        return v.strip()
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters')
        return v

class LocationRequest(BaseModel):
    user_id: str
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    pincode: Optional[str] = None

class DisasterResponse(BaseModel):
    analysis_id: str
    user_id: str
    location_name: str
    disaster_type: str
    risk_level: str
    risk_score: float
    confidence: float
    temperature: float
    humidity: float
    wind_speed: float
    rainfall: float
    earthquake_nearby: bool
    tips: List[str]
    last_update: str
    weather_description: str

# ==================== HELPER FUNCTIONS ====================

def hash_password(password: str) -> str:
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_id(prefix: str = "") -> str:
    """Generate unique ID"""
    return f"{prefix}{secrets.token_hex(16)}"

def geocode_location(city: str = None, pincode: str = None) -> tuple:
    """Convert city/pincode to coordinates using OpenWeather Geocoding"""
    if not city and not pincode:
        return None, None
    
    search_query = city if city else pincode
    url = f"http://api.openweathermap.org/geo/1.0/direct?q={search_query}&limit=1&appid={OPENWEATHER_API_KEY}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data:
                return data[0]['lat'], data[0]['lon'], data[0].get('name', search_query)
    except Exception as e:
        print(f"Geocoding error: {e}")
    
    return None, None, None

def get_weather_data(lat: float, lon: float) -> dict:
    """Fetch real-time weather data from OpenWeatherMap"""
    try:
        params = {
            'lat': lat,
            'lon': lon,
            'appid': OPENWEATHER_API_KEY,
            'units': 'metric'
        }
        response = requests.get(OPENWEATHER_URL, params=params, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Weather API error: {response.status_code}")
            return None
    except Exception as e:
        print(f"Weather fetch error: {e}")
        return None

def get_earthquake_data(lat: float, lon: float, radius_km: int = 500) -> dict:
    """Fetch real-time earthquake data from USGS"""
    try:
        # Get earthquakes within last 7 days within radius
        params = {
            'format': 'geojson',
            'latitude': lat,
            'longitude': lon,
            'maxradiuskm': radius_km,
            'starttime': (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
            'minmagnitude': 3.0
        }
        response = requests.get(USGS_EARTHQUAKE_URL, params=params, timeout=10)
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"USGS API error: {response.status_code}")
            return None
    except Exception as e:
        print(f"Earthquake fetch error: {e}")
        return None

def calculate_risk_score(weather_data: dict, earthquake_data: dict) -> dict:
    """
    AI Risk Scoring Algorithm
    Analyzes weather and seismic data to calculate disaster risk
    """
    risk_factors = {
        'flood': 0,
        'cyclone': 0,
        'earthquake': 0,
        'heatwave': 0,
        'storm': 0
    }
    
    if not weather_data:
        return {'type': 'Unknown', 'score': 0, 'level': 'Low', 'confidence': 0}
    
    # Extract weather parameters
    temp = weather_data.get('main', {}).get('temp', 0)
    humidity = weather_data.get('main', {}).get('humidity', 0)
    wind_speed = weather_data.get('wind', {}).get('speed', 0)
    rain = weather_data.get('rain', {}).get('1h', 0) if 'rain' in weather_data else 0
    weather_main = weather_data.get('weather', [{}])[0].get('main', '').lower()
    
    # Flood risk calculation
    if rain > 50:  # Heavy rainfall
        risk_factors['flood'] = 85
    elif rain > 20:
        risk_factors['flood'] = 60
    elif rain > 10:
        risk_factors['flood'] = 35
    
    if humidity > 90 and rain > 5:
        risk_factors['flood'] += 15
    
    # Cyclone/Storm risk
    if wind_speed > 25:  # Strong winds (90+ km/h)
        risk_factors['cyclone'] = 80
    elif wind_speed > 17:  # Gale force
        risk_factors['cyclone'] = 60
    elif wind_speed > 10:
        risk_factors['storm'] = 45
    
    if 'thunderstorm' in weather_main or 'tornado' in weather_main:
        risk_factors['storm'] += 30
    
    # Heatwave risk
    if temp > 40:
        risk_factors['heatwave'] = 85
    elif temp > 35:
        risk_factors['heatwave'] = 60
    elif temp > 32:
        risk_factors['heatwave'] = 40
    
    # Earthquake risk
    if earthquake_data and 'features' in earthquake_data:
        earthquakes = earthquake_data['features']
        if earthquakes:
            max_magnitude = max([eq['properties']['mag'] for eq in earthquakes])
            if max_magnitude >= 6.0:
                risk_factors['earthquake'] = 90
            elif max_magnitude >= 5.0:
                risk_factors['earthquake'] = 70
            elif max_magnitude >= 4.0:
                risk_factors['earthquake'] = 50
            elif max_magnitude >= 3.0:
                risk_factors['earthquake'] = 30
    
    # Determine primary disaster type
    primary_disaster = max(risk_factors, key=risk_factors.get)
    primary_score = risk_factors[primary_disaster]
    
    # Determine risk level
    if primary_score >= 70:
        risk_level = 'High'
        confidence = 85
    elif primary_score >= 40:
        risk_level = 'Medium'
        confidence = 70
    else:
        risk_level = 'Low'
        confidence = 60
    
    return {
        'type': primary_disaster.capitalize(),
        'score': primary_score,
        'level': risk_level,
        'confidence': confidence
    }

def get_disaster_tips(disaster_type: str, risk_level: str) -> List[str]:
    """Get personalized safety tips based on disaster type"""
    tips_database = {
        'Flood': [
            '🚨 Move to higher ground immediately',
            '💧 Store drinking water and non-perishable food',
            '📱 Keep phone charged and emergency contacts ready',
            '🚗 Avoid driving through flooded areas',
            '📦 Keep important documents in waterproof containers',
            '⚡ Turn off electricity if water enters your home'
        ],
        'Cyclone': [
            '🏠 Stay indoors and away from windows',
            '🔒 Secure loose outdoor items',
            '📻 Monitor weather updates continuously',
            '💡 Keep flashlights and batteries ready',
            '🚪 Identify the safest room in your house',
            '🆘 Know your evacuation route'
        ],
        'Earthquake': [
            '🛡️ Drop, Cover, and Hold On during shaking',
            '🚪 Stay away from windows and heavy furniture',
            '🏢 If outdoors, move to open areas',
            '🔥 Turn off gas and electricity after quake',
            '📱 Check for injuries and damage',
            '⚠️ Expect aftershocks'
        ],
        'Heatwave': [
            '💧 Drink plenty of water throughout the day',
            '🌡️ Stay in air-conditioned spaces',
            '☀️ Avoid outdoor activities during peak heat (11am-4pm)',
            '👕 Wear light-colored, loose-fitting clothing',
            '👴 Check on elderly neighbors',
            '🚗 Never leave children or pets in vehicles'
        ],
        'Storm': [
            '⚡ Unplug electrical appliances',
            '🏠 Stay indoors and away from windows',
            '🌳 Avoid trees and power lines',
            '📱 Charge devices before storm arrives',
            '🚗 Avoid driving in severe weather',
            '🔦 Keep emergency supplies accessible'
        ]
    }
    
    tips = tips_database.get(disaster_type, [
        '📋 Stay informed about local hazards',
        '🎒 Prepare an emergency kit',
        '📞 Know emergency contact numbers',
        '👨‍👩‍👧‍👦 Have a family communication plan'
    ])
    
    if risk_level == 'High':
        tips.insert(0, '🚨 HIGH RISK ALERT: Take immediate action!')
    
    return tips[:6]  # Return top 6 tips

# ==================== API ENDPOINTS ====================

@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "online",
        "service": "AI Disaster Predictor",
        "version": "2.0.0",
        "features": ["real-time weather", "earthquake detection", "AI risk scoring"],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/register")
async def register_user(user: UserRegister):
    """Register new user with duplicate validation"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Check for duplicate email
        cursor.execute("SELECT user_id FROM users WHERE email = ?", (user.email,))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        user_id = generate_id("user_")
        password_hash = hash_password(user.password)
        
        cursor.execute("""
            INSERT INTO users (user_id, full_name, email, phone, password_hash)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, user.full_name, user.email, user.phone, password_hash))
        
        conn.commit()
        
        return {
            "user_id": user_id,
            "full_name": user.full_name,
            "email": user.email,
            "message": "Registration successful"
        }

@app.post("/api/analyze", response_model=DisasterResponse)
async def analyze_disaster_risk(location: LocationRequest):
    """
    Real-time disaster risk analysis
    Fetches live weather and earthquake data, calculates AI risk score
    """
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Verify user exists
        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (location.user_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get coordinates
        lat, lon, location_name = None, None, None
        
        if location.latitude and location.longitude:
            lat, lon = location.latitude, location.longitude
            location_name = location.city or f"GPS: {lat:.2f}, {lon:.2f}"
        elif location.city or location.pincode:
            lat, lon, location_name = geocode_location(location.city, location.pincode)
            if not lat or not lon:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not geocode location. Please provide valid city or coordinates."
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide either coordinates or city/pincode"
            )
        
        # Fetch real-time data
        print(f"Fetching weather data for {location_name} ({lat}, {lon})...")
        weather_data = get_weather_data(lat, lon)
        
        print(f"Fetching earthquake data...")
        earthquake_data = get_earthquake_data(lat, lon)
        
        if not weather_data:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to fetch weather data. Please check API key or try again."
            )
        
        # Calculate risk using AI algorithm
        risk_analysis = calculate_risk_score(weather_data, earthquake_data)
        
        # Extract weather details
        temp = weather_data.get('main', {}).get('temp', 0)
        humidity = weather_data.get('main', {}).get('humidity', 0)
        wind_speed = weather_data.get('wind', {}).get('speed', 0)
        rainfall = weather_data.get('rain', {}).get('1h', 0) if 'rain' in weather_data else 0
        weather_desc = weather_data.get('weather', [{}])[0].get('description', 'N/A')
        
        earthquake_nearby = bool(earthquake_data and earthquake_data.get('features'))
        
        # Get safety tips
        tips = get_disaster_tips(risk_analysis['type'], risk_analysis['level'])
        
        # Save analysis to database
        analysis_id = generate_id("analysis_")
        cursor.execute("""
            INSERT INTO risk_analyses 
            (analysis_id, user_id, location_name, latitude, longitude, 
             disaster_type, risk_level, risk_score, confidence, 
             weather_data, seismic_data, tips)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            analysis_id, location.user_id, location_name, lat, lon,
            risk_analysis['type'], risk_analysis['level'], 
            risk_analysis['score'], risk_analysis['confidence'],
            json.dumps(weather_data), json.dumps(earthquake_data),
            json.dumps(tips)
        ))
        conn.commit()
        
        return DisasterResponse(
            analysis_id=analysis_id,
            user_id=location.user_id,
            location_name=location_name,
            disaster_type=risk_analysis['type'],
            risk_level=risk_analysis['level'],
            risk_score=risk_analysis['score'],
            confidence=risk_analysis['confidence'],
            temperature=temp,
            humidity=humidity,
            wind_speed=wind_speed,
            rainfall=rainfall,
            earthquake_nearby=earthquake_nearby,
            tips=tips,
            last_update=datetime.now().isoformat(),
            weather_description=weather_desc
        )

@app.get("/api/history/{user_id}")
async def get_user_history(user_id: str, limit: int = 10):
    """Get user's analysis history"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT analysis_id, location_name, disaster_type, risk_level, 
                   risk_score, confidence, created_at
            FROM risk_analyses
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))
        
        rows = cursor.fetchall()
        
        return {
            "user_id": user_id,
            "count": len(rows),
            "history": [dict(row) for row in rows]
        }

@app.get("/api/analysis/{analysis_id}")
async def get_analysis_details(analysis_id: str):
    """Get detailed analysis by ID"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM risk_analyses WHERE analysis_id = ?
        """, (analysis_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis not found"
            )
        
        result = dict(row)
        result['tips'] = json.loads(result['tips'])
        return result

if __name__ == "__main__":
    import uvicorn
    print("🌍 Starting AI Disaster Predictor API...")
    print("📡 Real-time data from OpenWeatherMap & USGS")
    print("🚀 Server will run on http://localhost:8000")
    print("📖 API docs: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
