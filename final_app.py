from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS, cross_origin
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from datetime import datetime, timedelta
import requests
import json
import re
import os

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app, resources={
    r"/*": {"origins": "*"},
    r"/api/*": {"methods": ["GET", "POST", "OPTIONS"]}
})

def fallback_geocode(query, exactly_one=True, timeout=10):
    """Fallback geocoding using OpenStreetMap's Nominatim API directly"""
    try:
        import urllib.parse
        import urllib.request
        
        base_url = "https://nominatim.openstreetmap.org/search?"
        params = {
            'q': query,
            'format': 'json',
            'limit': 1,
            'addressdetails': 1,
            'countrycodes': 'in'  # Focus on India
        }
        
        url = base_url + urllib.parse.urlencode(params)
        headers = {
            'User-Agent': 'DisasterPredictor/1.0 (your-email@example.com)'
        }
        
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode('utf-8'))
            
            if not data:
                return None
                
            result = data[0]
            
            # Create a simple object that mimics geopy's Location
            class Location:
                def __init__(self, data):
                    self.latitude = float(data['lat'])
                    self.longitude = float(data['lon'])
                    self.address = data.get('display_name', '')
                    self.raw = data
            
            return Location(result)
            
    except Exception as e:
        print(f"Fallback geocoding error: {e}")
        return None

# Initialize geocoder
try:
    geolocator = Nominatim(user_agent="disaster_predictor")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
except Exception as e:
    print(f"Primary geocoder initialization error: {e}")
    geolocator = None

# In-memory storage (for demo purposes)
weather_cache = {}

# Serve the main HTML file
@app.route('/')
def serve_index():
    return send_from_directory('.', 'index-complete.html')

# Serve static files
@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('.', path)

# Helper Functions
def get_weather_data(lat, lon):
    try:
        cache_key = f"{lat:.2f},{lon:.2f}"
        if cache_key in weather_cache:
            cached = weather_cache[cache_key]
            if (datetime.now() - cached['cached_at']).total_seconds() < 1800:  # 30 min cache
                return cached['data']

        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max&timezone=auto"
        
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if 'error' in data:
            raise Exception(data.get('reason', 'Weather data not available'))
        
        current = data.get('current', {})
        daily = data.get('daily', {})
        
        weather_data = {
            'temperature': current.get('temperature_2m'),
            'humidity': current.get('relative_humidity_2m'),
            'precipitation': current.get('precipitation', 0),
            'wind_speed': current.get('wind_speed_10m', 0),
            'weather_code': current.get('weather_code'),
            'condition': self._get_weather_condition(current.get('weather_code', 0)),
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
        
        weather_cache[cache_key] = {
            'data': weather_data,
            'cached_at': datetime.now()
        }
        
        return weather_data
        
    except Exception as e:
        print(f"Error getting weather data: {e}")
        # Return mock data if API fails
        return {
            'temperature': 25.0,
            'humidity': 65,
            'precipitation': 0.0,
            'wind_speed': 10.0,
            'weather_code': 0,
            'condition': 'Clear',
            'forecast': [
                {'date': (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'), 
                 'temp_max': 28, 
                 'temp_min': 22, 
                 'precipitation': 0, 
                 'weather_code': 0
                }
            ]
        }

def _get_weather_condition(code):
    """Convert weather code to human-readable condition"""
    conditions = {
        0: 'Clear sky',
        1: 'Mainly clear',
        2: 'Partly cloudy',
        3: 'Overcast',
        45: 'Foggy',
        48: 'Depositing rime fog',
        51: 'Light drizzle',
        53: 'Moderate drizzle',
        55: 'Dense drizzle',
        56: 'Light freezing drizzle',
        57: 'Dense freezing drizzle',
        61: 'Slight rain',
        63: 'Moderate rain',
        65: 'Heavy rain',
        66: 'Light freezing rain',
        67: 'Heavy freezing rain',
        71: 'Slight snow fall',
        73: 'Moderate snow fall',
        75: 'Heavy snow fall',
        77: 'Snow grains',
        80: 'Slight rain showers',
        81: 'Moderate rain showers',
        82: 'Violent rain showers',
        85: 'Slight snow showers',
        86: 'Heavy snow showers',
        95: 'Thunderstorm',
        96: 'Thunderstorm with slight hail',
        99: 'Thunderstorm with heavy hail'
    }
    return conditions.get(code, 'Unknown')

def analyze_disaster_risk(weather_data):
    risk_level = "Low"
    disaster_type = "None"
    recommendations = [
        'No significant risks detected',
        'Continue normal activities',
        'Stay informed about local weather'
    ]
    
    # Check for flood risk
    if weather_data['precipitation'] > 20:  # mm
        risk_level = "High"
        disaster_type = "Flood Risk"
        recommendations = [
            'Avoid flooded areas',
            'Move to higher ground if needed',
            'Follow local authority instructions'
        ]
    # Check for storm risk
    elif weather_data['wind_speed'] > 20:  # km/h
        risk_level = "High"
        disaster_type = "Storm Warning"
        recommendations = [
            'Secure loose outdoor items',
            'Stay indoors if possible',
            'Avoid travel during the storm'
        ]
    # Check for heat risk
    elif weather_data['temperature'] > 35:  # °C
        risk_level = "Medium"
        disaster_type = "Heat Wave"
        recommendations = [
            'Stay hydrated',
            'Avoid direct sun exposure',
            'Check on vulnerable individuals'
        ]
    
    return {
        'risk_level': risk_level,
        'disaster_type': disaster_type,
        'recommendations': recommendations
    }

# API Endpoints
@app.route('/api/location/search')
def search_location():
    try:
        query = request.args.get('q')
        if not query:
            return jsonify({'success': False, 'error': 'Please provide a location'}), 400
        
        # Add India as default country if not specified
        if not re.search(r'\b(india|in)\b', query, re.IGNORECASE):
            query = f"{query}, India"
        
        location = geocode(query)
        if not location:
            return jsonify({'success': False, 'error': 'Location not found'}), 404
        
        return jsonify({
            'success': True,
            'data': {
                'city': location.raw.get('display_name', 'Unknown').split(',')[0],
                'region': location.raw.get('address', {}).get('state', 'Unknown'),
                'country': location.raw.get('address', {}).get('country', 'India'),
                'latitude': location.latitude,
                'longitude': location.longitude,
                'display_name': location.address
            }
        })
        
    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search-location', methods=['POST', 'OPTIONS'])
@cross_origin()
def search_location_endpoint():
    print("\n=== New Location Search Request ===")
    try:
        data = request.get_json(silent=True)
        if not data or 'query' not in data:
            return jsonify({
                'success': False, 
                'error': 'Invalid request',
                'details': 'Query parameter is required'
            }), 400
            
        query = data['query'].strip()
        if not query:
            return jsonify({
                'success': False, 
                'error': 'Invalid request',
                'details': 'Query cannot be empty'
            }), 400
            
        print(f"Searching for location: {query}")
        
        # Add India as default country if not specified
        if not re.search(r'\b(india|in)\b', query, re.IGNORECASE):
            query = f"{query}, India"
        
        # Try primary geocoder first
        location = None
        if geolocator:
            try:
                print("Trying primary geocoder...")
                location = geolocator.geocode(query, exactly_one=True, timeout=10)
                if location:
                    print(f"Found location via primary geocoder: {location.address}")
            except Exception as e:
                print(f"Primary geocoder error: {e}")
        
        # If primary fails, try fallback
        if not location:
            print("Trying fallback geocoder...")
            location = fallback_geocode(query)
            if location:
                print(f"Found location via fallback geocoder: {location.address}")
        
        if not location:
            print(f"Location not found: {query}")
            return jsonify({
                'success': False, 
                'error': 'Location not found',
                'details': 'Please try a different location or check your spelling.'
            }), 404
            
        # Prepare consistent response format
        response_data = {
            'success': True,
            'data': {
                'latitude': location.latitude,
                'longitude': location.longitude,
                'display_name': location.address,
                'address': {
                    'city': location.raw.get('address', {}).get('city') or location.raw.get('address', {}).get('town') or location.raw.get('address', {}).get('village', ''),
                    'state': location.raw.get('address', {}).get('state', ''),
                    'country': location.raw.get('address', {}).get('country', 'India')
                }
            },
            'lat': location.latitude,  # Keep for backward compatibility
            'lng': location.longitude,  # Keep for backward compatibility
            'display_name': location.address  # Keep for backward compatibility
        }
        
        print(f"Returning location data for: {location.address}")
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Search error: {e}")
        return jsonify({'success': False, 'error': f'Error finding location: {str(e)}'}), 500

@app.route('/api/analyze', methods=['POST', 'OPTIONS'])
@cross_origin()
def analyze():
    try:
        data = request.json
        lat = data.get('lat')
        lon = data.get('lon')
        
        if not lat or not lon:
            return jsonify({'success': False, 'error': 'Latitude and longitude are required'}), 400
        
        weather = get_weather_data(lat, lon)
        risk_analysis = analyze_disaster_risk(weather)
        
        return jsonify({
            'success': True,
            'weather': weather,
            'risk_analysis': risk_analysis
        })
        
    except Exception as e:
        print(f"Analysis error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("\n🌍 AI Disaster Predictor Starting...")
    print("📍 Using OpenStreetMap for geocoding")
    print("🌤️  Using Open-Meteo for weather data")
    print("🚀 Server running at http://localhost:5000")
    print("📱 Open http://localhost:5000 in your browser\n")
    
    # Create necessary directories
    os.makedirs('static', exist_ok=True)
    
    app.run(debug=True, host='0.0.0.0', port=5000)