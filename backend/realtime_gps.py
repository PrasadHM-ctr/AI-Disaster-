"""
AI Disaster Predictor - Real-Time GPS Edition
Uses accurate GPS coordinates from device (not IP)
100% FREE APIs - No signup, no API keys, no credit card
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import httpx
from typing import Optional
from datetime import datetime
import uvicorn

app = FastAPI(
    title="AI Disaster Predictor - Real-Time GPS",
    description="Accurate disaster prediction using device GPS location",
    version="4.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== HELPER FUNCTIONS ====================

async def get_city_from_gps(lat: float, lon: float) -> dict:
    """
    Get city name from GPS coordinates using BigDataCloud (FREE, no key)
    """
    try:
        url = f"https://api.bigdatacloud.net/data/reverse-geocode-client?latitude={lat}&longitude={lon}&localityLanguage=en"
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            if response.status_code == 200:
                data = response.json()
                return {
                    "city": data.get("city") or data.get("locality") or data.get("principalSubdivision") or "Unknown",
                    "country": data.get("countryName", "Unknown"),
                    "region": data.get("principalSubdivision", ""),
                    "full_location": data.get("localityInfo", {}).get("administrative", [{}])[0].get("name", "")
                }
    except Exception as e:
        print(f"Geocoding error: {e}")
    return {"city": "Unknown", "country": "Unknown", "region": "", "full_location": ""}

async def get_weather_from_gps(lat: float, lon: float) -> dict:
    """
    Get real-time weather from GPS coordinates using Open-Meteo (FREE, no key)
    """
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code&timezone=auto"
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            if response.status_code == 200:
                data = response.json()
                current = data.get("current", {})
                return {
                    "temperature": current.get("temperature_2m", 0),
                    "humidity": current.get("relative_humidity_2m", 0),
                    "precipitation": current.get("precipitation", 0),
                    "wind_speed": current.get("wind_speed_10m", 0),
                    "weather_code": current.get("weather_code", 0),
                    "time": current.get("time", "")
                }
    except Exception as e:
        print(f"Weather error: {e}")
    return None

def calculate_disaster_risk(weather: dict) -> dict:
    """
    Calculate disaster risk based on weather conditions
    """
    if not weather:
        return {
            "disaster_type": "Unknown",
            "risk_level": "Low",
            "risk_score": 0,
            "tips": ["Unable to assess risk. Please try again."]
        }
    
    temp = weather.get("temperature", 0)
    humidity = weather.get("humidity", 0)
    rainfall = weather.get("precipitation", 0)
    wind_speed = weather.get("wind_speed", 0)
    
    # Risk calculation logic
    risks = {
        "flood": 0,
        "heatwave": 0,
        "cyclone": 0,
        "storm": 0
    }
    
    # Flood risk
    if rainfall > 10:
        risks["flood"] = 90
    elif rainfall > 5:
        risks["flood"] = 65
    elif rainfall > 2:
        risks["flood"] = 40
    
    if humidity > 85 and rainfall > 1:
        risks["flood"] += 10
    
    # Heatwave risk
    if temp > 38:
        risks["heatwave"] = 95
    elif temp > 35:
        risks["heatwave"] = 75
    elif temp > 32:
        risks["heatwave"] = 50
    
    # Cyclone/Storm risk
    if wind_speed > 30:
        risks["cyclone"] = 90
    elif wind_speed > 20:
        risks["storm"] = 70
    elif wind_speed > 15:
        risks["storm"] = 45
    
    # Determine primary disaster
    primary_disaster = max(risks, key=risks.get)
    primary_score = risks[primary_disaster]
    
    # Determine risk level
    if primary_score >= 70:
        risk_level = "High"
    elif primary_score >= 40:
        risk_level = "Medium"
    else:
        risk_level = "Low"
    
    # Get safety tips
    tips = get_safety_tips(primary_disaster, risk_level)
    
    return {
        "disaster_type": primary_disaster.capitalize(),
        "risk_level": risk_level,
        "risk_score": primary_score,
        "tips": tips
    }

def get_safety_tips(disaster_type: str, risk_level: str) -> list:
    """
    Get safety tips based on disaster type
    """
    tips_db = {
        "flood": [
            "Move to higher ground immediately",
            "Avoid low-lying areas and water crossings",
            "Keep valuables in waterproof containers",
            "Store drinking water and emergency supplies",
            "Monitor weather alerts continuously",
            "Avoid driving through flooded roads"
        ],
        "heatwave": [
            "Drink plenty of water throughout the day",
            "Stay in air-conditioned or cool spaces",
            "Avoid outdoor activities during peak heat (11am-4pm)",
            "Wear light-colored, loose-fitting clothing",
            "Check on elderly neighbors and vulnerable people",
            "Never leave children or pets in vehicles"
        ],
        "cyclone": [
            "Stay indoors and away from windows",
            "Secure loose outdoor items and furniture",
            "Monitor weather updates continuously",
            "Keep flashlights and batteries ready",
            "Know your evacuation route",
            "Store emergency supplies and food"
        ],
        "storm": [
            "Stay indoors during the storm",
            "Unplug electrical appliances",
            "Avoid trees and power lines",
            "Keep emergency supplies accessible",
            "Charge devices before storm arrives",
            "Stay away from windows"
        ]
    }
    
    tips = tips_db.get(disaster_type, [
        "Stay informed about local hazards",
        "Prepare an emergency kit",
        "Know emergency contact numbers",
        "Have a family communication plan"
    ])
    
    if risk_level == "High":
        tips = [f"🚨 HIGH RISK ALERT: Take immediate action!"] + tips
    
    return tips[:6]

# ==================== API ENDPOINTS ====================

# In-memory user storage
users_db = {}

class UserRegister(BaseModel):
    full_name: str
    email: str
    phone: Optional[str] = None
    password: str

@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "online",
        "service": "AI Disaster Predictor - Real-Time GPS Edition",
        "version": "4.0.0",
        "features": [
            "GPS-based location (not IP)",
            "Real-time weather data",
            "Accurate city detection",
            "AI disaster risk scoring"
        ],
        "apis": {
            "location": "BigDataCloud (free, no key)",
            "weather": "Open-Meteo (free, no key)"
        }
    }

@app.post("/api/register")
async def register_user(user: UserRegister):
    """Register a new user"""
    import hashlib
    import uuid
    
    # Check if email already exists
    for existing_user in users_db.values():
        if existing_user["email"] == user.email:
            raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    password_hash = hashlib.sha256(user.password.encode()).hexdigest()
    
    user_data = {
        "user_id": user_id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "created_at": datetime.now().isoformat()
    }
    
    users_db[user_id] = {**user_data, "password_hash": password_hash}
    
    print(f"✅ User registered: {user.full_name} ({user.email})")
    
    return user_data

@app.get("/api/realtime")
async def realtime_analysis(lat: float, lon: float):
    """
    Real-time disaster analysis using GPS coordinates
    
    Parameters:
    - lat: Latitude from device GPS
    - lon: Longitude from device GPS
    
    Returns:
    - City name (from GPS, not IP)
    - Real-time weather data
    - Disaster risk assessment
    - Safety tips
    """
    try:
        print(f"📍 Analyzing GPS location: {lat}, {lon}")
        
        # Fetch location and weather data in parallel
        location_data = await get_city_from_gps(lat, lon)
        weather_data = await get_weather_from_gps(lat, lon)
        
        if not weather_data:
            raise HTTPException(status_code=503, detail="Unable to fetch weather data")
        
        # Calculate disaster risk
        risk_data = calculate_disaster_risk(weather_data)
        
        # Build response
        response = {
            "success": True,
            "city": location_data["city"],
            "country": location_data["country"],
            "region": location_data["region"],
            "latitude": lat,
            "longitude": lon,
            "temperature": weather_data["temperature"],
            "humidity": weather_data["humidity"],
            "rainfall": weather_data["precipitation"],
            "wind_speed": weather_data["wind_speed"],
            "disaster_type": risk_data["disaster_type"],
            "risk_level": risk_data["risk_level"],
            "risk_score": risk_data["risk_score"],
            "tips": risk_data["tips"],
            "last_update": weather_data["time"]
        }
        
        print(f"✅ Analysis complete: {location_data['city']} - {risk_data['risk_level']} {risk_data['disaster_type']} risk")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """
    Test page with GPS location detection
    """
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Real-Time GPS Disaster Predictor</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
                background: white;
                border-radius: 20px;
                padding: 40px;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            }
            h1 {
                color: #333;
                margin-bottom: 10px;
                font-size: 32px;
            }
            .subtitle {
                color: #666;
                margin-bottom: 30px;
                font-size: 16px;
            }
            button {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 15px 40px;
                border-radius: 10px;
                font-size: 18px;
                cursor: pointer;
                transition: transform 0.2s;
                margin: 10px 5px;
            }
            button:hover {
                transform: translateY(-2px);
            }
            button:disabled {
                opacity: 0.5;
                cursor: not-allowed;
            }
            .result {
                background: #f8f9fa;
                padding: 25px;
                border-radius: 15px;
                margin-top: 25px;
                display: none;
            }
            .result.show {
                display: block;
                animation: fadeIn 0.5s;
            }
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }
            .location-info {
                background: #e3f2fd;
                padding: 20px;
                border-radius: 10px;
                margin: 15px 0;
            }
            .weather-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 15px;
                margin: 20px 0;
            }
            .weather-card {
                background: white;
                padding: 15px;
                border-radius: 10px;
                text-align: center;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .weather-card .value {
                font-size: 24px;
                font-weight: bold;
                color: #667eea;
                margin: 10px 0;
            }
            .weather-card .label {
                color: #666;
                font-size: 14px;
            }
            .risk-badge {
                display: inline-block;
                padding: 10px 20px;
                border-radius: 20px;
                font-weight: bold;
                margin: 15px 0;
                font-size: 18px;
            }
            .risk-high { background: #ff6b6b; color: white; }
            .risk-medium { background: #feca57; color: #333; }
            .risk-low { background: #48dbfb; color: white; }
            .tips {
                background: #fff3cd;
                padding: 20px;
                border-radius: 10px;
                margin-top: 20px;
            }
            .tips h3 {
                color: #856404;
                margin-bottom: 15px;
            }
            .tips ul {
                list-style: none;
                padding: 0;
            }
            .tips li {
                padding: 8px 0;
                border-bottom: 1px solid #ffeaa7;
                color: #333;
            }
            .tips li:last-child {
                border-bottom: none;
            }
            .loading {
                text-align: center;
                padding: 40px;
                color: #667eea;
                font-size: 18px;
            }
            .error {
                background: #ff6b6b;
                color: white;
                padding: 20px;
                border-radius: 10px;
                margin-top: 20px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🌍 Real-Time GPS Disaster Predictor</h1>
            <p class="subtitle">Using your device's GPS for accurate location detection</p>
            
            <button id="detectBtn" onclick="detectLocation()">
                📍 Detect My Location & Analyze Risk
            </button>
            
            <div id="loading" class="loading" style="display:none;">
                ⏳ Getting your GPS location and analyzing risk...
            </div>
            
            <div id="error" class="error" style="display:none;"></div>
            
            <div id="result" class="result">
                <div class="location-info">
                    <h2>📍 Your Location</h2>
                    <p><strong>City:</strong> <span id="city"></span></p>
                    <p><strong>Region:</strong> <span id="region"></span></p>
                    <p><strong>Country:</strong> <span id="country"></span></p>
                    <p><strong>Coordinates:</strong> <span id="coords"></span></p>
                </div>
                
                <h2>🌤️ Current Weather</h2>
                <div class="weather-grid">
                    <div class="weather-card">
                        <div class="label">Temperature</div>
                        <div class="value" id="temp">--</div>
                    </div>
                    <div class="weather-card">
                        <div class="label">Humidity</div>
                        <div class="value" id="humidity">--</div>
                    </div>
                    <div class="weather-card">
                        <div class="label">Rainfall</div>
                        <div class="value" id="rainfall">--</div>
                    </div>
                    <div class="weather-card">
                        <div class="label">Wind Speed</div>
                        <div class="value" id="wind">--</div>
                    </div>
                </div>
                
                <h2>⚠️ Disaster Risk Assessment</h2>
                <div>
                    <strong>Disaster Type:</strong> <span id="disaster"></span><br>
                    <strong>Risk Level:</strong> <span id="riskBadge" class="risk-badge"></span><br>
                    <strong>Risk Score:</strong> <span id="score"></span>
                </div>
                
                <div class="tips">
                    <h3>🛡️ Safety Tips</h3>
                    <ul id="tipsList"></ul>
                </div>
            </div>
        </div>
        
        <script>
            async function detectLocation() {
                const btn = document.getElementById('detectBtn');
                const loading = document.getElementById('loading');
                const error = document.getElementById('error');
                const result = document.getElementById('result');
                
                // Hide previous results
                result.classList.remove('show');
                error.style.display = 'none';
                
                // Check if geolocation is supported
                if (!navigator.geolocation) {
                    error.textContent = '❌ Geolocation is not supported by your browser';
                    error.style.display = 'block';
                    return;
                }
                
                // Disable button and show loading
                btn.disabled = true;
                loading.style.display = 'block';
                
                // Get GPS location
                navigator.geolocation.getCurrentPosition(
                    async (position) => {
                        const lat = position.coords.latitude;
                        const lon = position.coords.longitude;
                        
                        console.log(`GPS Location: ${lat}, ${lon}`);
                        
                        try {
                            // Call backend API
                            const response = await fetch(`http://127.0.0.1:8000/api/realtime?lat=${lat}&lon=${lon}`);
                            const data = await response.json();
                            
                            if (data.success) {
                                // Display location
                                document.getElementById('city').textContent = data.city;
                                document.getElementById('region').textContent = data.region || 'N/A';
                                document.getElementById('country').textContent = data.country;
                                document.getElementById('coords').textContent = `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
                                
                                // Display weather
                                document.getElementById('temp').textContent = `${data.temperature}°C`;
                                document.getElementById('humidity').textContent = `${data.humidity}%`;
                                document.getElementById('rainfall').textContent = `${data.rainfall}mm`;
                                document.getElementById('wind').textContent = `${data.wind_speed} km/h`;
                                
                                // Display risk
                                document.getElementById('disaster').textContent = data.disaster_type;
                                const riskBadge = document.getElementById('riskBadge');
                                riskBadge.textContent = data.risk_level;
                                riskBadge.className = `risk-badge risk-${data.risk_level.toLowerCase()}`;
                                document.getElementById('score').textContent = `${data.risk_score}%`;
                                
                                // Display tips
                                const tipsList = document.getElementById('tipsList');
                                tipsList.innerHTML = '';
                                data.tips.forEach(tip => {
                                    const li = document.createElement('li');
                                    li.textContent = tip;
                                    tipsList.appendChild(li);
                                });
                                
                                // Show result
                                result.classList.add('show');
                            } else {
                                throw new Error('Failed to get analysis');
                            }
                        } catch (err) {
                            error.textContent = `❌ Error: ${err.message}`;
                            error.style.display = 'block';
                        } finally {
                            loading.style.display = 'none';
                            btn.disabled = false;
                        }
                    },
                    (err) => {
                        loading.style.display = 'none';
                        btn.disabled = false;
                        error.textContent = `❌ Location Error: ${err.message}. Please allow location access.`;
                        error.style.display = 'block';
                    },
                    {
                        enableHighAccuracy: true,
                        timeout: 10000,
                        maximumAge: 0
                    }
                );
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    print("╔════════════════════════════════════════════════════════╗")
    print("║                                                        ║")
    print("║   🌍 Real-Time GPS Disaster Predictor Starting! 🌍    ║")
    print("║                                                        ║")
    print("╚════════════════════════════════════════════════════════╝")
    print("")
    print("🚀 Server: http://127.0.0.1:8000")
    print("🧪 Test Page: http://127.0.0.1:8000/test")
    print("📖 API Docs: http://127.0.0.1:8000/docs")
    print("")
    print("📡 FREE APIs (NO KEYS NEEDED):")
    print("  ✅ BigDataCloud - GPS to City name")
    print("  ✅ Open-Meteo - Real-time weather")
    print("")
    print("💡 Uses device GPS for accurate location (not IP)")
    print("════════════════════════════════════════════════════════")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
