# 🌍 AI Disaster Predictor

A full-stack web application that provides localized disaster risk predictions and preparedness tips to help families stay safe.

## ✨ Features

- **User Registration**: Simple onboarding with validation
- **Location-based Analysis**: Enter city, pin code, or GPS coordinates
- **Risk Assessment**: Get personalized disaster risk levels
- **Preparedness Tips**: Actionable safety recommendations
- **Visual Dashboard**: Interactive risk breakdown charts
- **Session Persistence**: Automatic login restoration

## 🛠️ Tech Stack

### Frontend
- **HTML5** - Semantic markup
- **CSS3** - Modern styling with gradients and animations
- **Vanilla JavaScript** - No frameworks, pure JS
- **Canvas API** - Custom risk visualization charts

### Backend
- **Node.js** - JavaScript runtime
- **Express.js** - Web server framework
- **CORS** - Cross-origin resource sharing
- **In-memory storage** - Demo data persistence

## 📋 Prerequisites

Before running this project, make sure you have:

- **Node.js** (v14 or higher) - [Download here](https://nodejs.org/)
- **npm** (comes with Node.js)

## 🚀 Installation & Setup

### Step 1: Install Dependencies

Open your terminal in the project directory and run:

```bash
npm install
```

This will install:
- `express` - Web server framework
- `cors` - Enable cross-origin requests
- `nodemon` (dev) - Auto-restart server on changes

### Step 2: Start the Server

Run the server with:

```bash
npm start
```

Or for development (auto-restart on file changes):

```bash
npm run dev
```

### Step 3: Open the Application

Once the server is running, open your browser and go to:

```
http://localhost:3000
```

You should see the AI Disaster Predictor landing page!

## 📡 API Endpoints

### 1. Register User
```http
POST /api/register
Content-Type: application/json

{
  "fullName": "Priya Sharma",
  "age": "35",
  "contact": "priya@example.com",
  "password": "secure123"
}
```

### 2. Submit Location & Get Analysis
```http
POST /api/location
Content-Type: application/json

{
  "user_id": "user_1234567890_abc123",
  "city": "Chennai",
  "pincode": "600001",
  "gps": "13.0827,80.2707"
}
```

### 3. Get Analysis by User ID
```http
GET /api/analysis/:user_id
```

### 4. Health Check
```http
GET /api/health
```

## 🎯 How to Use

1. **Register**: Enter your name, age, contact, and create a password
2. **Location**: Provide your city, pin code, or GPS coordinates
3. **View Results**: See your personalized risk assessment and tips
4. **Stay Safe**: Follow the preparedness recommendations

## 🗂️ Project Structure

```
pol/
├── index.html          # Frontend HTML structure
├── styles.css          # CSS styling
├── script.js           # Frontend JavaScript logic
├── server.js           # Backend Express server
├── package.json        # Node.js dependencies
├── .gitignore         # Git ignore rules
└── README.md          # This file
```

## 🔒 Security Notes

⚠️ **This is a demo application**. For production use:

- Hash passwords using bcrypt
- Use a real database (MongoDB, PostgreSQL, etc.)
- Add JWT authentication
- Implement rate limiting
- Add input sanitization
- Use HTTPS
- Add environment variables for sensitive data

## 🧪 Testing the Application

### Test User Registration
1. Fill in the registration form
2. Ensure validation works (alphabets for name, numbers for age)
3. Submit and verify you're redirected to location page

### Test Location Analysis
1. Enter a city like "Chennai", "Mumbai", or "Delhi"
2. Add a pin code (any 6-digit number)
3. Optionally add GPS coordinates
4. Submit and verify the dashboard shows risk analysis

### Test Different Cities
Try these cities to see different risk levels:
- **Chennai** - Medium flood risk (65%)
- **Mumbai** - High flood risk (75%)
- **Delhi** - Medium air quality risk (45%)
- **Bangalore** - Low drought risk (30%)
- **Lagos** - High flood risk (70%)

## 🐛 Troubleshooting

### Port Already in Use
If you see "Port 3000 is already in use":
```bash
# Windows
netstat -ano | findstr :3000
taskkill /PID <PID> /F

# Mac/Linux
lsof -ti:3000 | xargs kill -9
```

### Dependencies Not Installing
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules
npm install
```

### Server Not Starting
- Check if Node.js is installed: `node --version`
- Ensure you're in the correct directory
- Check for syntax errors in server.js

## 🚀 Future Enhancements

- [ ] Real AI/ML disaster prediction model
- [ ] Integration with weather APIs
- [ ] Real-time alerts and notifications
- [ ] Mobile app version
- [ ] Multi-language support
- [ ] Historical disaster data visualization
- [ ] Community reporting features
- [ ] Emergency contact management

## 📝 License

MIT License - Feel free to use this project for learning and development.

## 🤝 Contributing

This is a demo project, but suggestions and improvements are welcome!

## 📞 Support

For issues or questions, please check the troubleshooting section or review the code comments.

---

**Made with ❤️ for family safety and disaster preparedness**
