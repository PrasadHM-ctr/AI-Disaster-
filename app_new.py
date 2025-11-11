from flask import Flask, jsonify, request, session, send_from_directory
from flask_cors import CORS
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from datetime import datetime, timedelta
import requests
import json
import re
import os
from functools import wraps

app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = 'your-secret-key-here'  # In production, use environment variable
CORS(app, supports_credentials=True, resources={
    r"/*": {"origins": "*"}
})

# Initialize geocoder
try:
    geolocator = Nominatim(user_agent="ai_disaster_predictor")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
except Exception as e:
    print(f"Geocoder initialization error: {e}")
    geolocator = None

# In-memory storage (for demo purposes)
users_db = {}

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

# Helper Functions
def get_weather_data(lat, lon):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max&timezone=auto"
        
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if 'error' in data:
            raise Exception(data.get('reason', 'Weather data not available'))
        
        current = data.get('current', {})
        daily = data.get('daily', {})
        
        weather_data = {
            'temperature': current.get('temperature_2m', 0),
            'humidity': current.get('relative_humidity_2m', 0),
            'precipitation': current.get('precipitation', 0),
            'wind_speed': current.get('wind_speed_10m', 0),
            'weather_code': current.get('weather_code', 0),
            'forecast': []
        }
        
        # Add forecast for next 3 days
        for i in range(min(3, len(daily.get('time', [])))):
            weather_data['forecast'].append({
                'date': daily['time'][i],
                'temp_max': daily['temperature_2m_max'][i],
                'temp_min': daily['temperature_2m_min'][i],
                'precipitation': daily.get('precipitation_sum', [0]*3)[i],
                'weather_code': daily.get('weather_code', [0]*3)[i]
            })
        
        return weather_data
        
    except Exception as e:
        print(f"Weather API error: {e}")
        return None

def analyze_disaster_risk(weather_data):
    if not weather_data:
        return {
            'risk_level': 'Unknown',
            'disaster_type': 'Data Unavailable',
            'recommendations': [
                'Weather data is currently unavailable',
                'Please try again later'
            ]
        }
    
    risk_level = "Low"
    disaster_type = "None"
    recommendations = [
        'Stay informed about local weather conditions',
        'Keep emergency supplies ready'
    ]
    
    if weather_data['precipitation'] > 20:  # mm
        risk_level = "High"
        disaster_type = "Flood Risk"
        recommendations.append('Avoid flooded areas and move to higher ground')
    elif weather_data['wind_speed'] > 20:  # km/h
        risk_level = "High"
        disaster_type = "Storm Warning"
        recommendations.append('Stay indoors and secure loose objects')
    
    return {
        'risk_level': risk_level,
        'disaster_type': disaster_type,
        'recommendations': recommendations
    }

def get_location_from_query(query):
    try:
        if not query:
            return None
            
        # Add India to query if not already present
        if not re.search(r'\b(india|in)\b', query, re.IGNORECASE):
            query = f"{query}, India"
        
        location = geocode(query)
        if not location:
            return None
            
        # Extract address components
        address = location.raw.get('address', {})
        return {
            'city': address.get('city') or address.get('town') or address.get('village') or 'Unknown',
            'region': address.get('state', 'Unknown'),
            'country': address.get('country', 'India'),
            'latitude': location.latitude,
            'longitude': location.longitude,
            'display_name': location.address
        }
    except Exception as e:
        print(f"Geocoding error: {e}")
        return None

# API Endpoints
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/auth/me')
@login_required
def get_current_user():
    user_id = session.get('user_id')
    for user in users_db.values():
        if user['id'] == user_id:
            return jsonify({
                'success': True,
                'user': {
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email']
                }
            })
    return jsonify({'success': False, 'error': 'User not found'}), 404

@app.route('/api/location/search')
def search_location():
    try:
        query = request.args.get('q')
        if not query:
            return jsonify({'success': False, 'error': 'Please provide a location'}), 400
            
        location = get_location_from_query(query)
        if not location:
            return jsonify({'success': False, 'error': 'Location not found'}), 404
            
        return jsonify({
            'success': True,
            'data': location
        })
        
    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({'success': False, 'error': 'Failed to search location'}), 500

@app.route('/api/analyze', methods=['POST'])
@login_required
def analyze():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
            
        lat = data.get('lat')
        lon = data.get('lon')
        
        if not all([lat, lon]):
            return jsonify({'success': False, 'error': 'Latitude and longitude are required'}), 400
            
        # Get weather data
        weather = get_weather_data(lat, lon)
        
        # Analyze disaster risk
        risk_analysis = analyze_disaster_risk(weather)
        
        return jsonify({
            'success': True,
            'weather': weather,
            'risk_analysis': risk_analysis
        })
        
    except Exception as e:
        print(f"Analysis error: {e}")
        return jsonify({'success': False, 'error': 'Analysis failed'}), 500

if __name__ == '__main__':
    print("\n🌍 AI Disaster Predictor API Starting...")
    print("📍 Using OpenStreetMap for geocoding")
    print("🌤️  Using Open-Meteo for weather data")
    print("🚀 Server running at http://localhost:5000\n")
    app.run(debug=True)
