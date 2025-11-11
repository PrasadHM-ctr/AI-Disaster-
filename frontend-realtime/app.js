// Real-Time AI Disaster Predictor - Frontend JavaScript
// Connects to Python FastAPI backend with GPS support

const API_BASE_URL = 'http://127.0.0.1:8000';

let currentUser = null;
let lastAnalysis = null;
let autoRefreshInterval = null;

// ==================== PAGE NAVIGATION ====================

function showPage(pageId) {
    document.querySelectorAll('[id^="page-"]').forEach(page => {
        page.classList.add('hidden');
    });
    document.getElementById(pageId).classList.remove('hidden');
}

function showLocationPage() {
    showPage('page-location');
    stopAutoRefresh();
    // Auto-detect location when page shows
    setTimeout(() => {
        detectLocationFromIP();
    }, 500);
}

function showDashboard() {
    showPage('page-dashboard');
    document.getElementById('loading-state').classList.remove('hidden');
    document.getElementById('results-container').classList.add('hidden');
}

// ==================== USER MANAGEMENT ====================

function saveUser(userData) {
    currentUser = userData;
    localStorage.setItem('disaster_user', JSON.stringify(userData));
    updateUserInfo();
}

function loadUser() {
    const saved = localStorage.getItem('disaster_user');
    if (saved) {
        currentUser = JSON.parse(saved);
        updateUserInfo();
        return true;
    }
    return false;
}

function updateUserInfo() {
    if (currentUser) {
        document.getElementById('user-info').classList.remove('hidden');
        document.getElementById('user-info').classList.add('flex');
        document.getElementById('user-name').textContent = currentUser.full_name;
    }
}

function logout() {
    localStorage.removeItem('disaster_user');
    localStorage.removeItem('last_analysis');
    currentUser = null;
    lastAnalysis = null;
    stopAutoRefresh();
    showPage('page-register');
    document.getElementById('user-info').classList.add('hidden');
    document.getElementById('register-form').reset();
}

// ==================== API CALLS ====================

async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.detail || 'API request failed');
        }
        
        return result;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// ==================== REGISTRATION ====================

document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const submitBtn = e.target.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Registering...';
    submitBtn.disabled = true;
    
    try {
        const userData = {
            full_name: document.getElementById('reg-name').value.trim(),
            email: document.getElementById('reg-email').value.trim(),
            phone: document.getElementById('reg-phone').value.trim() || null,
            password: document.getElementById('reg-password').value
        };
        
        const result = await apiCall('/api/register', 'POST', userData);
        
        saveUser(result);
        showNotification('Registration successful! Welcome ' + result.full_name, 'success');
        showLocationPage();
        
    } catch (error) {
        showNotification(error.message || 'Registration failed', 'error');
    } finally {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    }
});

// ==================== LOCATION & ANALYSIS ====================

document.getElementById('location-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    if (!currentUser) {
        showNotification('Please register first', 'error');
        return;
    }
    
    const city = document.getElementById('loc-city').value.trim();
    const pincode = document.getElementById('loc-pincode').value.trim();
    const lat = document.getElementById('loc-lat').value;
    const lon = document.getElementById('loc-lon').value;
    
    if (!city && !pincode && (!lat || !lon)) {
        showNotification('Please provide city, pincode, or coordinates', 'error');
        return;
    }
    
    const locationData = {
        user_id: currentUser.user_id,
        city: city || null,
        pincode: pincode || null,
        latitude: lat ? parseFloat(lat) : null,
        longitude: lon ? parseFloat(lon) : null
    };
    
    await analyzeLocation(locationData);
});

async function analyzeLocation(locationData) {
    showDashboard();
    
    try {
        // Use Python FastAPI realtime endpoint
        const lat = locationData.latitude;
        const lon = locationData.longitude;
        
        if (!lat || !lon) {
            throw new Error('GPS coordinates required');
        }
        
        const result = await apiCall(`/api/realtime?lat=${lat}&lon=${lon}`);
        
        // Transform response to match expected format
        const transformedResult = {
            ...result,
            user_id: locationData.user_id,
            location_name: `${result.city}, ${result.country}`,
            last_update: result.last_update || new Date().toISOString(),
            temperature: result.temperature,
            humidity: result.humidity,
            wind_speed: result.wind_speed,
            rainfall: result.rainfall,
            disaster_type: result.disaster_type,
            risk_level: result.risk_level,
            risk_score: result.risk_score,
            confidence: result.risk_score, // Use risk_score as confidence
            tips: result.tips || [],
            weather_description: `${result.temperature}°C, ${result.rainfall}mm rain`,
            earthquake_nearby: false
        };
        
        lastAnalysis = transformedResult;
        localStorage.setItem('last_analysis', JSON.stringify(transformedResult));
        
        displayResults(transformedResult);
        startAutoRefresh(locationData);
        
    } catch (error) {
        showNotification(error.message || 'Analysis failed. Please check if Python server is running on port 8000.', 'error');
        showLocationPage();
    }
}

async function refreshAnalysis() {
    if (!lastAnalysis || !currentUser) return;
    
    const locationData = {
        user_id: currentUser.user_id,
        latitude: lastAnalysis.latitude,
        longitude: lastAnalysis.longitude
    };
    
    showNotification('Refreshing data...', 'info');
    await analyzeLocation(locationData);
}

// ==================== DISPLAY RESULTS ====================

function displayResults(data) {
    document.getElementById('loading-state').classList.add('hidden');
    document.getElementById('results-container').classList.remove('hidden');
    
    // Risk Level
    const riskBadge = document.getElementById('risk-badge');
    riskBadge.textContent = data.risk_level;
    riskBadge.className = `text-4xl font-bold mb-2 ${getRiskColor(data.risk_level)}`;
    
    document.getElementById('risk-score').textContent = `${data.risk_score.toFixed(1)}%`;
    
    const riskProgress = document.getElementById('risk-progress');
    riskProgress.style.width = `${data.risk_score}%`;
    riskProgress.className = `h-2 rounded-full transition-all duration-500 ${getRiskBgColor(data.risk_level)}`;
    
    // Alert Banner
    const alertBanner = document.getElementById('alert-banner');
    if (data.risk_level === 'High') {
        alertBanner.classList.remove('hidden');
        alertBanner.className = 'mb-6 p-6 rounded-2xl text-white shadow-lg risk-high';
    } else {
        alertBanner.classList.add('hidden');
    }
    
    // Disaster Type
    document.getElementById('disaster-type').textContent = data.disaster_type;
    document.getElementById('confidence').textContent = `${data.confidence}%`;
    
    // Location
    document.getElementById('location-name').textContent = data.location_name;
    const updateTime = new Date(data.last_update);
    document.getElementById('last-update').textContent = updateTime.toLocaleString();
    
    // Weather Details
    document.getElementById('temperature').textContent = `${data.temperature.toFixed(1)}°C`;
    document.getElementById('humidity').textContent = `${data.humidity}%`;
    document.getElementById('wind-speed').textContent = `${data.wind_speed.toFixed(1)} m/s`;
    document.getElementById('rainfall').textContent = data.rainfall > 0 ? `${data.rainfall.toFixed(1)} mm` : 'None';
    
    // Safety Tips
    const tipsList = document.getElementById('tips-list');
    tipsList.innerHTML = '';
    data.tips.forEach(tip => {
        const li = document.createElement('li');
        li.className = 'flex items-start space-x-3 p-3 bg-gray-50 rounded-lg';
        li.innerHTML = `
            <i class="fas fa-check-circle text-green-500 mt-1"></i>
            <span class="text-gray-700">${tip}</span>
        `;
        tipsList.appendChild(li);
    });
    
    showNotification(`Analysis complete! Risk level: ${data.risk_level}`, 'success');
}

function getRiskColor(level) {
    const colors = {
        'High': 'text-red-600',
        'Medium': 'text-yellow-600',
        'Low': 'text-green-600'
    };
    return colors[level] || 'text-gray-600';
}

function getRiskBgColor(level) {
    const colors = {
        'High': 'bg-red-500',
        'Medium': 'bg-yellow-500',
        'Low': 'bg-green-500'
    };
    return colors[level] || 'bg-gray-500';
}

// ==================== AUTO REFRESH ====================

function startAutoRefresh(locationData) {
    stopAutoRefresh();
    // Refresh every 5 minutes
    autoRefreshInterval = setInterval(() => {
        console.log('Auto-refreshing data...');
        analyzeLocation(locationData);
    }, 5 * 60 * 1000);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// ==================== GEOLOCATION ====================

async function detectLocationFromIP() {
    try {
        showNotification('Detecting your location...', 'info');
        
        // Try the new free API endpoint
        const result = await apiCall('/api/location');
        
        if (result.success && result.location) {
            const loc = result.location;
            document.getElementById('loc-lat').value = loc.latitude.toFixed(6);
            document.getElementById('loc-lon').value = loc.longitude.toFixed(6);
            document.getElementById('loc-city').value = loc.city || '';
            document.getElementById('loc-pincode').value = '';
            
            showNotification(`📍 Location: ${loc.city}, ${loc.country}`, 'success');
            console.log('✅ Location detected:', loc);
        } else {
            throw new Error('Could not detect location');
        }
    } catch (error) {
        console.error('Location detection error:', error);
        showNotification('Could not auto-detect location. Try GPS or manual entry.', 'error');
    }
}

function getCurrentLocation() {
    if (!navigator.geolocation) {
        showNotification('Geolocation not supported. Trying IP-based detection...', 'info');
        detectLocationFromIP();
        return;
    }
    
    showNotification('Getting your GPS location...', 'info');
    
    navigator.geolocation.getCurrentPosition(
        async (position) => {
            const lat = position.coords.latitude.toFixed(6);
            const lon = position.coords.longitude.toFixed(6);
            
            document.getElementById('loc-lat').value = lat;
            document.getElementById('loc-lon').value = lon;
            
            // Reverse geocode to get city name
            try {
                const result = await apiCall(`/api/geocode/reverse?lat=${lat}&lon=${lon}`);
                if (result.success && result.location) {
                    document.getElementById('loc-city').value = result.location.city || '';
                }
            } catch (error) {
                console.log('Reverse geocoding failed');
            }
            
            document.getElementById('loc-pincode').value = '';
            showNotification('GPS location detected!', 'success');
        },
        (error) => {
            showNotification('GPS failed. Trying IP-based detection...', 'info');
            detectLocationFromIP();
        }
    );
}

// Auto-detect location on page load
async function autoDetectLocation() {
    const cityInput = document.getElementById('loc-city');
    const latInput = document.getElementById('loc-lat');
    
    // Only auto-detect if fields are empty
    if (!cityInput.value && !latInput.value) {
        try {
            await detectLocationFromIP();
        } catch (error) {
            console.log('Auto-detection skipped');
        }
    }
}

// ==================== NOTIFICATIONS ====================

function showNotification(message, type = 'info') {
    const colors = {
        success: 'bg-green-500',
        error: 'bg-red-500',
        info: 'bg-blue-500',
        warning: 'bg-yellow-500'
    };
    
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 ${colors[type]} text-white px-6 py-4 rounded-lg shadow-lg z-50 transform transition-all duration-300`;
    notification.innerHTML = `
        <div class="flex items-center space-x-3">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.opacity = '0';
        notification.style.transform = 'translateX(100%)';
        setTimeout(() => notification.remove(), 300);
    }, 4000);
}

// ==================== INITIALIZATION ====================

document.addEventListener('DOMContentLoaded', () => {
    // Check if user is logged in
    if (loadUser()) {
        // Check if there's a saved analysis
        const savedAnalysis = localStorage.getItem('last_analysis');
        if (savedAnalysis) {
            lastAnalysis = JSON.parse(savedAnalysis);
            showDashboard();
            displayResults(lastAnalysis);
            
            // Offer to refresh
            setTimeout(() => {
                if (confirm('Would you like to refresh the data with latest information?')) {
                    refreshAnalysis();
                }
            }, 1000);
        } else {
            showLocationPage();
            // Auto-detect location after a short delay
            setTimeout(autoDetectLocation, 500);
        }
    } else {
        showPage('page-register');
    }
    
    // Check API connection
    apiCall('/')
        .then(data => {
            console.log('✅ Connected to API:', data);
            showNotification('✅ Connected! Using 100% free APIs (no keys needed)', 'success');
        })
        .catch(error => {
            console.error('❌ API connection failed:', error);
            showNotification('⚠️ Cannot connect to server. Make sure it is running on port 8080.', 'warning');
        });
});

// Clean up on page unload
window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
});
