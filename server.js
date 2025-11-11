const express = require('express');
const cors = require('cors');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname)));

// In-memory database (for demo purposes)
const users = [];
const locations = [];

// Helper function to generate user ID
function generateUserId() {
  return 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

// Helper function to calculate risk based on location
function calculateRisk(city, pincode, gps) {
  // Mock disaster prediction logic
  const riskFactors = {
    'chennai': { score: 65, type: 'Flood', level: 'Medium' },
    'mumbai': { score: 75, type: 'Flood', level: 'High' },
    'delhi': { score: 45, type: 'Air Quality', level: 'Medium' },
    'kolkata': { score: 60, type: 'Cyclone', level: 'Medium' },
    'bangalore': { score: 30, type: 'Drought', level: 'Low' },
    'hyderabad': { score: 35, type: 'Heat Wave', level: 'Low' },
    'lagos': { score: 70, type: 'Flood', level: 'High' },
    'default': { score: 50, type: 'General Risk', level: 'Medium' }
  };

  const cityLower = (city || '').toLowerCase();
  const risk = riskFactors[cityLower] || riskFactors['default'];

  return risk;
}

// Helper function to get disaster tips
function getDisasterTips(disasterType) {
  const tips = {
    'Flood': [
      'Keep emergency supplies ready (water, food, first aid)',
      'Know your evacuation routes and higher ground locations',
      'Monitor weather alerts and warnings regularly',
      'Avoid walking or driving through flood waters',
      'Store important documents in waterproof containers'
    ],
    'Cyclone': [
      'Secure loose outdoor items and board up windows',
      'Stock up on non-perishable food and water',
      'Keep battery-powered radio and flashlights ready',
      'Identify the safest room in your house',
      'Stay indoors during the cyclone'
    ],
    'Earthquake': [
      'Secure heavy furniture and appliances to walls',
      'Practice "Drop, Cover, and Hold On" drills',
      'Keep emergency supplies in accessible locations',
      'Identify safe spots in each room (under tables, doorways)',
      'Have a family communication plan'
    ],
    'Drought': [
      'Conserve water by fixing leaks and reducing usage',
      'Store adequate water supplies for emergencies',
      'Protect crops with mulching and efficient irrigation',
      'Monitor water quality regularly',
      'Follow local water restrictions'
    ],
    'Heat Wave': [
      'Stay hydrated and drink plenty of water',
      'Avoid outdoor activities during peak heat hours',
      'Use fans and air conditioning when possible',
      'Check on elderly neighbors and vulnerable people',
      'Wear light-colored, loose-fitting clothing'
    ],
    'Air Quality': [
      'Monitor air quality index (AQI) daily',
      'Use air purifiers indoors',
      'Wear N95 masks when going outside',
      'Limit outdoor activities on high pollution days',
      'Keep windows closed during poor air quality'
    ],
    'General Risk': [
      'Prepare an emergency kit with essentials',
      'Create a family emergency communication plan',
      'Know your local emergency services contacts',
      'Stay informed about local hazards',
      'Practice emergency drills regularly'
    ]
  };

  return tips[disasterType] || tips['General Risk'];
}

// API Routes

// Register/Login endpoint
app.post('/api/register', (req, res) => {
  try {
    const { fullName, age, contact, password } = req.body;

    // Validation
    if (!fullName || !age || !contact || !password) {
      return res.status(400).json({ error: 'All fields are required' });
    }

    if (!/^[A-Za-z\s]+$/.test(fullName)) {
      return res.status(400).json({ error: 'Full name must contain only alphabets' });
    }

    if (isNaN(age) || Number(age) < 0) {
      return res.status(400).json({ error: 'Invalid age' });
    }

    if (password.length < 6) {
      return res.status(400).json({ error: 'Password must be at least 6 characters' });
    }

    // Check if user already exists
    const existingUser = users.find(u => u.contact === contact);
    if (existingUser) {
      return res.json(existingUser);
    }

    // Create new user
    const user = {
      user_id: generateUserId(),
      fullName,
      age: Number(age),
      contact,
      password, // In production, hash this!
      created_at: new Date().toISOString()
    };

    users.push(user);
    console.log(`✅ User registered: ${fullName} (${user.user_id})`);

    // Return user without password
    const { password: _, ...userResponse } = user;
    res.json(userResponse);
  } catch (error) {
    console.error('Registration error:', error);
    res.status(500).json({ error: 'Server error during registration' });
  }
});

// Location and analysis endpoint
app.post('/api/location', (req, res) => {
  try {
    const { user_id, city, pincode, gps } = req.body;

    // Validation
    if (!user_id) {
      return res.status(400).json({ error: 'User ID is required' });
    }

    if (!city && !pincode && !gps) {
      return res.status(400).json({ error: 'At least one location field is required' });
    }

    // Find user
    const user = users.find(u => u.user_id === user_id);
    if (!user) {
      return res.status(404).json({ error: 'User not found' });
    }

    // Calculate risk
    const risk = calculateRisk(city, pincode, gps);
    const tips = getDisasterTips(risk.type);

    // Create location summary
    const locationParts = [];
    if (city) locationParts.push(city);
    if (pincode) locationParts.push(pincode);
    if (gps) locationParts.push(`GPS: ${gps}`);
    const location_summary = locationParts.join(', ');

    // Create analysis
    const analysis = {
      user_id,
      fullName: user.fullName,
      location_summary,
      city: city || '',
      pincode: pincode || '',
      gps: gps || '',
      risk_level: risk.level,
      score: risk.score,
      disaster_type: risk.type,
      disaster_desc: `Based on your location, ${risk.type.toLowerCase()} is the primary concern. Risk level: ${risk.level}`,
      tips: tips,
      notes: `Analysis for ${user.fullName} in ${location_summary}. The area shows a ${risk.level.toLowerCase()} risk level (${risk.score}%) for ${risk.type.toLowerCase()}. Please follow the preparedness tips to ensure your family's safety. This is a demo prediction based on general regional patterns.`,
      analyzed_at: new Date().toISOString()
    };

    // Store location
    const existingLocationIndex = locations.findIndex(l => l.user_id === user_id);
    if (existingLocationIndex >= 0) {
      locations[existingLocationIndex] = analysis;
    } else {
      locations.push(analysis);
    }

    console.log(`✅ Location analyzed for ${user.fullName}: ${location_summary} - Risk: ${risk.level}`);

    res.json(analysis);
  } catch (error) {
    console.error('Location analysis error:', error);
    res.status(500).json({ error: 'Server error during analysis' });
  }
});

// Get analysis by user ID
app.get('/api/analysis/:user_id', (req, res) => {
  try {
    const { user_id } = req.params;

    const analysis = locations.find(l => l.user_id === user_id);
    if (!analysis) {
      return res.status(404).json({ error: 'No analysis found for this user' });
    }

    res.json(analysis);
  } catch (error) {
    console.error('Get analysis error:', error);
    res.status(500).json({ error: 'Server error retrieving analysis' });
  }
});

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({
    status: 'ok',
    timestamp: new Date().toISOString(),
    users: users.length,
    locations: locations.length
  });
});

// Serve index.html for root path
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// Serve index-complete.html
app.get('/complete', (req, res) => {
  res.sendFile(path.join(__dirname, 'index-complete.html'));
});

// Start server
app.listen(PORT, () => {
  console.log('╔════════════════════════════════════════════════════════╗');
  console.log('║                                                        ║');
  console.log('║     🌍 AI Disaster Predictor Server Running 🌍        ║');
  console.log('║                                                        ║');
  console.log('╚════════════════════════════════════════════════════════╝');
  console.log('');
  console.log(`🚀 Server: http://localhost:${PORT}`);
  console.log(`📊 Health: http://localhost:${PORT}/api/health`);
  console.log('');
  console.log('API Endpoints:');
  console.log('  POST /api/register     - Register new user');
  console.log('  POST /api/location     - Submit location & get analysis');
  console.log('  GET  /api/analysis/:id - Get analysis by user ID');
  console.log('');
  console.log('Press Ctrl+C to stop the server');
  console.log('════════════════════════════════════════════════════════');
});

// Error handling
process.on('uncaughtException', (error) => {
  console.error('❌ Uncaught Exception:', error);
});

process.on('unhandledRejection', (error) => {
  console.error('❌ Unhandled Rejection:', error);
});
