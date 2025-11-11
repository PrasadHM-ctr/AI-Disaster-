from flask import Blueprint, request, jsonify
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from datetime import datetime, timedelta
import requests

# Create blueprint
disaster_bp = Blueprint('disaster', __name__)

# Initialize geocoder
try:
    geolocator = Nominatim(user_agent="disaster_predictor")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)
except Exception as e:
    print(f"Geocoder initialization error: {e}")
    geolocator = None

# In-memory storage (for demo purposes)
weather_cache = {}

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
            'condition': _get_weather_condition(current.get('weather_code', 0)),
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
    weather_codes = {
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
    return weather_codes.get(code, 'Unknown')

def analyze_disaster_risk(weather_data):
    """Analyze disaster risk based on weather data"""
    risk_level = 'Low'
    risk_factors = []
    
    # Check for heavy rain/flood risk
    if weather_data['precipitation'] > 20:  # mm
        risk_level = 'High'
        risk_factors.append('Heavy rainfall')
    elif weather_data['precipitation'] > 10:
        if risk_level != 'High':
            risk_level = 'Moderate'
        risk_factors.append('Moderate rainfall')
    
    # Check for high wind risk
    if weather_data['wind_speed'] > 50:  # km/h
        risk_level = 'High'
        risk_factors.append('High winds')
    elif weather_data['wind_speed'] > 30:
        if risk_level != 'High':
            risk_level = 'Moderate'
        risk_factors.append('Moderate winds')
    
    # Check for extreme temperatures
    if 'forecast' in weather_data and weather_data['forecast']:
        for day in weather_data['forecast']:
            if day.get('temp_max', 0) > 35:  # °C
                risk_level = 'High' if risk_level != 'High' else 'High'
                risk_factors.append('Extreme heat')
                break
    
    return {
        'risk_level': risk_level,
        'risk_factors': risk_factors,
        'recommendations': get_recommendations(risk_level, risk_factors)
    }

def get_recommendations(risk_level, risk_factors):
    """Get recommendations based on risk level and factors"""
    recommendations = []
    
    if risk_level == 'High':
        recommendations.append("Take immediate action to protect life and property.")
        recommendations.append("Follow emergency instructions from local authorities.")
    elif risk_level == 'Moderate':
        recommendations.append("Be prepared to take action.")
        recommendations.append("Stay informed about the latest weather updates.")
    else:
        recommendations.append("No immediate action needed.")
    
    if 'Heavy rainfall' in risk_factors or 'Moderate rainfall' in risk_factors:
        recommendations.append("Be aware of potential flooding in low-lying areas.")
    if 'High winds' in risk_factors:
        recommendations.append("Secure loose outdoor items that could be blown away.")
    if 'Extreme heat' in risk_factors:
        recommendations.append("Stay hydrated and avoid prolonged exposure to the sun.")
    
    return recommendations

# API Endpoints
@disaster_bp.route('/search-location', methods=['POST'])
def search_location():
    data = request.get_json()
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Location query is required'}), 400
    
    try:
        location = geocode(query)
        if not location:
            return jsonify({'error': 'Location not found'}), 404
        
        return jsonify({
            'name': location.address,
            'lat': location.latitude,
            'lng': location.longitude
        })
    except Exception as e:
        print(f"Error geocoding location: {e}")
        return jsonify({'error': 'Error finding location'}), 500

@disaster_bp.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    lat = data.get('lat')
    lng = data.get('lng')
    
    if not lat or not lng:
        return jsonify({'error': 'Latitude and longitude are required'}), 400
    
    try:
        # Get weather data
        weather_data = get_weather_data(lat, lng)
        
        # Analyze disaster risk
        risk_analysis = analyze_disaster_risk(weather_data)
        
        return jsonify({
            'weather': weather_data,
            'risk_analysis': risk_analysis
        })
    except Exception as e:
        print(f"Error analyzing location: {e}")
        return jsonify({'error': 'Error analyzing location'}), 500
