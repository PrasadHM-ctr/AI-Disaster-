/**
 * 100% FREE Real-Time Disaster Predictor
 * NO API KEYS NEEDED - ALL FREE APIS
 * Uses: IP-API + Open-Meteo + USGS
 */

const express = require('express');
const cors = require('cors');
const https = require('https');
const http = require('http');
const crypto = require('crypto');

const app = express();
const PORT = process.env.PORT || 8080;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static('frontend-realtime'));

// In-memory storage
const users = new Map();
const analyses = new Map();

// ==================== HELPER FUNCTIONS ====================

function makeRequest(url) {
    return new Promise((resolve, reject) => {
        const protocol = url.startsWith('https') ? https : http;
        protocol.get(url, (res) => {
            let data = '';
            res.on('data', (chunk) => data += chunk);
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch (e) {
                    resolve(null);
                }
            });
        }).on('error', reject);
    });
}

function hashPassword(password) {
    return crypto.createHash('sha256').update(password).digest('hex');
}

function generateId(prefix = '') {
    return prefix + crypto.randomBytes(16).toString('hex');
}

// ==================== FREE API FUNCTIONS ====================

async function getLocationFromIP() {
    try {
        // FREE: IP-API.com - No key needed
        const url = 'http://ip-api.com/json/';
        const data = await makeRequest(url);
        if (data && data.status === 'success') {
            return {
                city: data.city,
                country: data.country,
                latitude: data.lat,
                longitude: data.lon,
                region: data.regionName
            };
        }
    } catch (error) {
        console.error('IP location error:', error);
    }
    return null;
}

async function getWeatherData(lat, lon) {
    try {
        // FREE: Open-Meteo - No key needed, no limits!
        const url = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code&timezone=auto`;
        const data = await makeRequest(url);
        
        if (data && data.current) {
            const current = data.current;
            return {
                temperature: current.temperature_2m,
                humidity: current.relative_humidity_2m,
                precipitation: current.precipitation,
                wind_speed: current.wind_speed_10m,
                weather_code: current.weather_code,
                time: current.time
            };
        }
    } catch (error) {
        console.error('Weather API error:', error);
    }
    return null;
}

async function getEarthquakeData(lat, lon) {
    try {
        // FREE: USGS Earthquake - No key needed
        const startDate = new Date();
        startDate.setDate(startDate.getDate() - 7);
        const url = `https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude=${lat}&longitude=${lon}&maxradiuskm=500&minmagnitude=3.0&starttime=${startDate.toISOString().split('T')[0]}`;
        const data = await makeRequest(url);
        return data;
    } catch (error) {
        console.error('Earthquake API error:', error);
    }
    return { features: [] };
}

function calculateDisasterRisk(weather, earthquakes) {
    const risks = {
        flood: 0,
        heatwave: 0,
        cyclone: 0,
        storm: 0,
        earthquake: 0
    };
    
    if (!weather) {
        return {
            disaster_type: 'Unknown',
            risk_level: 'Low',
            risk_score: 0,
            confidence: 0
        };
    }
    
    const temp = weather.temperature || 0;
    const humidity = weather.humidity || 0;
    const precipitation = weather.precipitation || 0;
    const windSpeed = weather.wind_speed || 0;
    
    // Flood Risk Logic
    if (precipitation > 10) {
        risks.flood = 85;
    } else if (precipitation > 5) {
        risks.flood = 60;
    } else if (precipitation > 2) {
        risks.flood = 35;
    }
    
    // Add humidity factor
    if (humidity > 85 && precipitation > 1) {
        risks.flood += 15;
    }
    
    // Heatwave Risk Logic
    if (temp > 38) {
        risks.heatwave = 90;
    } else if (temp > 35) {
        risks.heatwave = 70;
    } else if (temp > 32) {
        risks.heatwave = 45;
    }
    
    // Cyclone/Storm Risk Logic
    if (windSpeed > 30) {
        risks.cyclone = 85;
    } else if (windSpeed > 20) {
        risks.storm = 65;
    } else if (windSpeed > 15) {
        risks.storm = 40;
    }
    
    // Earthquake Risk
    if (earthquakes && earthquakes.features && earthquakes.features.length > 0) {
        const maxMag = Math.max(...earthquakes.features.map(eq => eq.properties.mag));
        if (maxMag >= 6.0) {
            risks.earthquake = 95;
        } else if (maxMag >= 5.0) {
            risks.earthquake = 75;
        } else if (maxMag >= 4.0) {
            risks.earthquake = 55;
        } else if (maxMag >= 3.0) {
            risks.earthquake = 35;
        }
    }
    
    // Determine primary disaster
    const primaryDisaster = Object.keys(risks).reduce((a, b) => 
        risks[a] > risks[b] ? a : b
    );
    const primaryScore = risks[primaryDisaster];
    
    // Determine risk level
    let riskLevel, confidence;
    if (primaryScore >= 70) {
        riskLevel = 'High';
        confidence = 90;
    } else if (primaryScore >= 40) {
        riskLevel = 'Medium';
        confidence = 75;
    } else {
        riskLevel = 'Low';
        confidence = 60;
    }
    
    return {
        disaster_type: primaryDisaster.charAt(0).toUpperCase() + primaryDisaster.slice(1),
        risk_level: riskLevel,
        risk_score: primaryScore,
        confidence: confidence
    };
}

function getSafetyTips(disasterType, riskLevel) {
    const tips = {
        'Flood': [
            '🚨 Move to higher ground immediately',
            '💧 Store drinking water and emergency supplies',
            '📱 Keep phone charged and emergency contacts ready',
            '🚗 Avoid driving through flooded areas',
            '📦 Keep important documents in waterproof containers',
            '⚡ Turn off electricity if water enters your home'
        ],
        'Heatwave': [
            '💧 Drink plenty of water throughout the day',
            '🌡️ Stay in air-conditioned or cool spaces',
            '☀️ Avoid outdoor activities during peak heat (11am-4pm)',
            '👕 Wear light-colored, loose-fitting clothing',
            '👴 Check on elderly neighbors and vulnerable people',
            '🚗 Never leave children or pets in vehicles'
        ],
        'Cyclone': [
            '🏠 Stay indoors and away from windows',
            '🔒 Secure loose outdoor items and furniture',
            '📻 Monitor weather updates continuously',
            '💡 Keep flashlights and batteries ready',
            '🚪 Identify the safest room in your house',
            '🆘 Know your evacuation route and shelter locations'
        ],
        'Storm': [
            '⚡ Unplug electrical appliances',
            '🏠 Stay indoors and away from windows',
            '🌳 Avoid trees and power lines',
            '📱 Charge devices before storm arrives',
            '🚗 Avoid driving in severe weather',
            '🔦 Keep emergency supplies accessible'
        ],
        'Earthquake': [
            '🛡️ Drop, Cover, and Hold On during shaking',
            '🚪 Stay away from windows and heavy furniture',
            '🏢 If outdoors, move to open areas',
            '🔥 Turn off gas and electricity after quake',
            '📱 Check for injuries and damage',
            '⚠️ Expect aftershocks and be prepared'
        ]
    };
    
    let tipList = tips[disasterType] || [
        '📋 Stay informed about local hazards',
        '🎒 Prepare an emergency kit with essentials',
        '📞 Know emergency contact numbers',
        '👨‍👩‍👧‍👦 Have a family communication plan',
        '🏥 Know location of nearest hospital',
        '📻 Keep a battery-powered radio'
    ];
    
    if (riskLevel === 'High') {
        tipList = ['🚨 HIGH RISK ALERT: Take immediate action!', ...tipList];
    }
    
    return tipList.slice(0, 6);
}

// ==================== API ENDPOINTS ====================

app.get('/', (req, res) => {
    res.json({
        status: 'online',
        service: '100% Free Real-Time Disaster Predictor',
        version: '3.0.0',
        apis: {
            location: 'IP-API (free, no key)',
            weather: 'Open-Meteo (free, no key)',
            earthquakes: 'USGS (free, no key)'
        },
        features: ['real-time weather', 'earthquake detection', 'AI risk scoring', 'auto-location'],
        timestamp: new Date().toISOString()
    });
});

// Get current location from IP
app.get('/api/location', async (req, res) => {
    try {
        const location = await getLocationFromIP();
        if (location) {
            res.json({
                success: true,
                location: location
            });
        } else {
            res.status(404).json({ error: 'Could not detect location' });
        }
    } catch (error) {
        console.error('Location error:', error);
        res.status(500).json({ error: 'Server error' });
    }
});

// Get weather for specific location
app.get('/api/weather', async (req, res) => {
    try {
        let { lat, lon } = req.query;
        
        // If no coordinates provided, use IP location
        if (!lat || !lon) {
            const location = await getLocationFromIP();
            if (location) {
                lat = location.latitude;
                lon = location.longitude;
            } else {
                return res.status(400).json({ error: 'Location required' });
            }
        }
        
        const weather = await getWeatherData(parseFloat(lat), parseFloat(lon));
        
        if (weather) {
            res.json({
                success: true,
                weather: weather,
                location: { latitude: lat, longitude: lon }
            });
        } else {
            res.status(404).json({ error: 'Could not fetch weather data' });
        }
    } catch (error) {
        console.error('Weather error:', error);
        res.status(500).json({ error: 'Server error' });
    }
});

// Get disaster risk assessment
app.get('/api/disaster-risk', async (req, res) => {
    try {
        let { lat, lon } = req.query;
        
        // If no coordinates, use IP location
        if (!lat || !lon) {
            const location = await getLocationFromIP();
            if (location) {
                lat = location.latitude;
                lon = location.longitude;
            } else {
                return res.status(400).json({ error: 'Location required' });
            }
        }
        
        console.log(`📡 Analyzing disaster risk for location: ${lat}, ${lon}`);
        
        // Fetch all data in parallel
        const [location, weather, earthquakes] = await Promise.all([
            getLocationFromIP(),
            getWeatherData(parseFloat(lat), parseFloat(lon)),
            getEarthquakeData(parseFloat(lat), parseFloat(lon))
        ]);
        
        if (!weather) {
            return res.status(503).json({ error: 'Could not fetch weather data' });
        }
        
        // Calculate risk
        const risk = calculateDisasterRisk(weather, earthquakes);
        const tips = getSafetyTips(risk.disaster_type, risk.risk_level);
        
        const response = {
            success: true,
            location: {
                city: location?.city || 'Unknown',
                country: location?.country || 'Unknown',
                latitude: lat,
                longitude: lon
            },
            weather: {
                temperature: weather.temperature,
                humidity: weather.humidity,
                precipitation: weather.precipitation,
                wind_speed: weather.wind_speed,
                last_update: weather.time
            },
            disaster: {
                type: risk.disaster_type,
                risk_level: risk.risk_level,
                risk_score: risk.risk_score,
                confidence: risk.confidence
            },
            earthquakes: {
                detected: earthquakes.features?.length || 0,
                nearby: earthquakes.features?.length > 0
            },
            safety_tips: tips,
            timestamp: new Date().toISOString()
        };
        
        console.log(`✅ Risk assessment complete: ${risk.risk_level} - ${risk.disaster_type}`);
        
        res.json(response);
        
    } catch (error) {
        console.error('Disaster risk error:', error);
        res.status(500).json({ error: 'Server error during risk assessment' });
    }
});

// User registration
app.post('/api/register', (req, res) => {
    try {
        const { full_name, email, password } = req.body;
        
        if (!full_name || !email || !password) {
            return res.status(400).json({ error: 'All fields required' });
        }
        
        if (password.length < 6) {
            return res.status(400).json({ error: 'Password must be at least 6 characters' });
        }
        
        // Check duplicate
        for (let user of users.values()) {
            if (user.email === email) {
                return res.status(400).json({ error: 'Email already registered' });
            }
        }
        
        const userId = generateId('user_');
        const user = {
            user_id: userId,
            full_name,
            email,
            password_hash: hashPassword(password),
            created_at: new Date().toISOString()
        };
        
        users.set(userId, user);
        console.log(`✅ User registered: ${full_name}`);
        
        const { password_hash, ...userResponse } = user;
        res.json(userResponse);
        
    } catch (error) {
        console.error('Registration error:', error);
        res.status(500).json({ error: 'Server error' });
    }
});

// Full analysis (combines everything)
app.post('/api/analyze', async (req, res) => {
    try {
        const { user_id, latitude, longitude, city } = req.body;
        
        if (!user_id) {
            return res.status(400).json({ error: 'User ID required' });
        }
        
        if (!users.has(user_id)) {
            return res.status(404).json({ error: 'User not found' });
        }
        
        let lat = latitude;
        let lon = longitude;
        let locationName = city || 'Unknown';
        
        // Auto-detect if no coordinates
        if (!lat || !lon) {
            const location = await getLocationFromIP();
            if (location) {
                lat = location.latitude;
                lon = location.longitude;
                locationName = `${location.city}, ${location.country}`;
            } else {
                return res.status(400).json({ error: 'Could not determine location' });
            }
        }
        
        // Fetch all data
        const [weather, earthquakes] = await Promise.all([
            getWeatherData(lat, lon),
            getEarthquakeData(lat, lon)
        ]);
        
        if (!weather) {
            return res.status(503).json({ error: 'Weather data unavailable' });
        }
        
        // Calculate risk
        const risk = calculateDisasterRisk(weather, earthquakes);
        const tips = getSafetyTips(risk.disaster_type, risk.risk_level);
        
        // Save analysis
        const analysisId = generateId('analysis_');
        const analysis = {
            analysis_id: analysisId,
            user_id,
            location_name: locationName,
            latitude: lat,
            longitude: lon,
            disaster_type: risk.disaster_type,
            risk_level: risk.risk_level,
            risk_score: risk.risk_score,
            confidence: risk.confidence,
            temperature: weather.temperature,
            humidity: weather.humidity,
            wind_speed: weather.wind_speed,
            rainfall: weather.precipitation,
            earthquake_nearby: earthquakes.features?.length > 0,
            tips: tips,
            last_update: new Date().toISOString(),
            weather_description: `Temp: ${weather.temperature}°C, Rain: ${weather.precipitation}mm`,
            created_at: new Date().toISOString()
        };
        
        analyses.set(analysisId, analysis);
        
        console.log(`✅ Analysis complete: ${locationName} - ${risk.risk_level} risk`);
        
        res.json(analysis);
        
    } catch (error) {
        console.error('Analysis error:', error);
        res.status(500).json({ error: 'Server error' });
    }
});

// Get user history
app.get('/api/history/:user_id', (req, res) => {
    try {
        const { user_id } = req.params;
        const limit = parseInt(req.query.limit) || 10;
        
        const userAnalyses = Array.from(analyses.values())
            .filter(a => a.user_id === user_id)
            .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
            .slice(0, limit);
        
        res.json({
            user_id,
            count: userAnalyses.length,
            history: userAnalyses
        });
    } catch (error) {
        console.error('History error:', error);
        res.status(500).json({ error: 'Server error' });
    }
});

// Start server
app.listen(PORT, () => {
    console.log('╔════════════════════════════════════════════════════════╗');
    console.log('║                                                        ║');
    console.log('║   🌍 100% FREE Disaster Predictor Running! 🌍         ║');
    console.log('║                                                        ║');
    console.log('╚════════════════════════════════════════════════════════╝');
    console.log('');
    console.log(`🚀 Server: http://localhost:${PORT}`);
    console.log(`🌐 Frontend: http://localhost:${PORT}`);
    console.log('');
    console.log('📡 FREE APIs (NO KEYS NEEDED):');
    console.log('  ✅ IP-API.com - Location detection');
    console.log('  ✅ Open-Meteo - Real-time weather');
    console.log('  ✅ USGS - Earthquake data');
    console.log('');
    console.log('🎯 API Endpoints:');
    console.log('  GET  /api/location        - Auto-detect location');
    console.log('  GET  /api/weather         - Get weather data');
    console.log('  GET  /api/disaster-risk   - Full risk assessment');
    console.log('  POST /api/register        - Register user');
    console.log('  POST /api/analyze         - Complete analysis');
    console.log('');
    console.log('💡 100% Free - No API keys - No signup - No limits!');
    console.log('════════════════════════════════════════════════════════');
});

process.on('uncaughtException', (error) => {
    console.error('❌ Error:', error.message);
});

process.on('unhandledRejection', (error) => {
    console.error('❌ Error:', error.message);
});
