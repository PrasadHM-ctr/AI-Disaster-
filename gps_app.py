from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import httpx
import asyncio
import re

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LocationResponse(BaseModel):
    display_name: str
    latitude: float
    longitude: float
    address: Dict[str, Any]

class DisasterResponse(BaseModel):
    city: str
    latitude: float
    longitude: float
    temperature: float
    humidity: float
    rainfall: float
    wind_speed: float
    disaster_type: str
    risk_level: str
    tips: List[str]

async def search_location(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Search for locations by name or pincode"""
    # Check if query is a pincode (5 or 6 digits)
    is_pincode = re.match(r'^\d{5,6}$', query.strip())
    
    try:
        if is_pincode:
            print(f"Searching for pincode: {query}")
            # Search by pincode (using Nominatim with country code IN for India)
            url = f"https://nominatim.openstreetmap.org/search?postalcode={query}&country=India&format=json&addressdetails=1&limit={limit}&countrycodes=in"
        else:
            # Search by location name (using OpenStreetMap Nominatim)
            url = f"https://nominatim.openstreetmap.org/search?q={query}&format=json&addressdetails=1&limit={limit}&countrycodes=in"
        
        headers = {"User-Agent": "AI-Disaster-Predictor/1.0 (your-email@example.com)"}
        
        async with httpx.AsyncClient() as client:
            print(f"Making request to: {url}")
            response = await client.get(url, headers=headers, timeout=10.0)
            response.raise_for_status()
            
            locations = response.json()
            print(f"Received {len(locations)} results")
            if not locations:
                return []
            
            # Format the response
            formatted_locations = []
            for loc in locations:
                address = loc.get('address', {})
                formatted = {
                    'display_name': loc.get('display_name', ''),
                    'latitude': float(loc.get('lat', 0)),
                    'longitude': float(loc.get('lon', 0)),
                    'address': {
                        'city': address.get('city') or address.get('town') or address.get('village') or '',
                        'state': address.get('state', ''),
                        'country': address.get('country', 'India'),
                        'postcode': address.get('postcode', '')
                    }
                }
                formatted_locations.append(formatted)
                
            return formatted_locations
            
    except httpx.HTTPStatusError as e:
        print(f"HTTP error occurred: {e}")
        return []
    except Exception as e:
        print(f"Error searching for location: {e}")
        return []

async def get_location_data(lat: float, lon: float) -> dict:
    """Get location data using reverse geocoding"""
    # First try bigdatacloud
    try:
        url = f"https://api.bigdatacloud.net/data/reverse-geocode-client?latitude={lat}&longitude={lon}&localityLanguage=en"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json()
    except:
        pass
    
    # Fallback to Nominatim
    url = f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json&addressdetails=1"
    headers = {"User-Agent": "AI-Disaster-Predictor/1.0"}
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers, timeout=10.0)
        if response.status_code == 200:
            data = response.json()
            return {
                'city': data.get('address', {}).get('city') or 
                       data.get('address', {}).get('town') or 
                       data.get('address', {}).get('village', 'Unknown'),
                'address': data.get('address', {})
            }
        return {'city': 'Unknown Location', 'address': {}}

async def get_weather_data(lat: float, lon: float) -> dict:
    """Get weather data from Open-Meteo API"""
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}&"
        "current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m&"
        "timezone=auto"
    )
    async with httpx.AsyncClient() as client:
        response = await client.get(url, timeout=10.0)
        return response.json()

def analyze_disaster_risk(weather_data: dict, is_hilly: bool = False) -> dict:
    """Analyze disaster risk based on weather data"""
    current = weather_data.get('current', {})
    
    temperature = current.get('temperature_2m', 0)
    humidity = current.get('relative_humidity_2m', 0)
    rainfall = current.get('precipitation', 0)
    wind_speed = current.get('wind_speed_10m', 0)
    
    disaster_type = "None"
    risk_level = "Low"
    tips = ["No significant risks detected."]
    
    # Risk assessment logic
    if rainfall > 10:
        disaster_type = "Flood"
        risk_level = "High"
        tips = [
            "Avoid crossing flooded areas or moving water.",
            "Move to higher ground if flooding occurs.",
            "Do not drive through flooded roads."
        ]
    elif temperature > 38:
        disaster_type = "Heatwave"
        risk_level = "High" if temperature > 40 else "Medium"
        tips = [
            "Stay hydrated and drink plenty of water.",
            "Avoid direct sun exposure during peak hours.",
            "Wear light-colored, loose-fitting clothing."
        ]
    elif wind_speed > 30:
        disaster_type = "Cyclone"
        risk_level = "High" if wind_speed > 40 else "Medium"
        tips = [
            "Stay indoors and away from windows.",
            "Secure loose outdoor items.",
            "Follow local authority instructions."
        ]
    elif is_hilly and rainfall > 6:
        disaster_type = "Landslide"
        risk_level = "High" if rainfall > 10 else "Medium"
        tips = [
            "Be alert for slope cracks or unusual sounds.",
            "Avoid steep hill roads after rainfall.",
            "Move to a safer location if needed."
        ]
    
    return {
        "temperature": round(temperature, 1),
        "humidity": round(humidity, 1),
        "rainfall": round(rainfall, 1),
        "wind_speed": round(wind_speed, 1),
        "disaster_type": disaster_type,
        "risk_level": risk_level,
        "tips": tips
    }

@app.get("/api/search")
async def search_location_endpoint(
    query: str = Query(..., description="Location name or pincode to search for"),
    limit: int = Query(5, description="Maximum number of results to return")
):
    """Search for locations by name or pincode"""
    if not query or len(query.strip()) < 2:
        raise HTTPException(status_code=400, detail="Query must be at least 2 characters long")
    
    locations = await search_location(query, limit)
    if not locations:
        raise HTTPException(status_code=404, detail="No locations found")
        
    return locations

@app.get("/api/realtime")
async def get_realtime_data(
    lat: float = Query(None, description="Latitude of the location"),
    lon: float = Query(None, description="Longitude of the location"),
    query: str = Query(None, description="Location name or pincode to search for")
) -> DisasterResponse:
    """Get real-time disaster prediction for given GPS coordinates or location query"""
    try:
        # If query is provided instead of lat/lon, search for the location first
        if query and (lat is None or lon is None):
            locations = await search_location(query, limit=1)
            if not locations:
                raise HTTPException(status_code=404, detail="Location not found")
            location = locations[0]
            lat, lon = location['latitude'], location['longitude']
            location_data = {
                'city': location['address'].get('city') or 
                       location['address'].get('town') or 
                       location['address'].get('village') or 
                       location['display_name'].split(',')[0],
                'address': location['address']
            }
        else:
            # Get location data from coordinates
            location_data = await get_location_data(lat, lon)
        
        # Get weather data
        weather_data = await get_weather_data(lat, lon)
        
        # Check if we got valid responses
        if not location_data or 'city' not in location_data:
            raise HTTPException(status_code=404, detail="Location not found")
            
        if not weather_data or 'current' not in weather_data:
            raise HTTPException(status_code=503, detail="Weather service unavailable")
        
        # Check if the area is hilly (simplified check - in a real app, use terrain data)
        is_hilly = any(term in location_data.get('localityInfo', {}).get('informative', [{}])[0].get('name', '').lower() 
                      for term in ['hill', 'mountain', 'ghat'])
        
        # Analyze disaster risk
        analysis = analyze_disaster_risk(weather_data, is_hilly)
        
        # Prepare response
        return {
            "city": location_data.get('city', 'Unknown Location'),
            "latitude": lat,
            "longitude": lon,
            **analysis
        }
        
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
