@echo off
echo ╔════════════════════════════════════════════════════════╗
echo ║                                                        ║
echo ║   🌍 Real-Time AI Disaster Predictor Starting 🌍      ║
echo ║                                                        ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo [1/3] Checking Python installation...
python --version
if errorlevel 1 (
    echo ❌ Python not found! Please install Python 3.8+
    pause
    exit /b 1
)
echo.
echo [2/3] Installing backend dependencies...
cd backend
pip install -r requirements.txt
echo.
echo [3/3] Starting FastAPI server...
echo.
echo ✅ Backend will run on: http://localhost:8000
echo ✅ API Documentation: http://localhost:8000/docs
echo ✅ Frontend: Open frontend-realtime/index.html in browser
echo.
echo ⚠️  IMPORTANT: Make sure you've added your OpenWeatherMap API key!
echo     Edit backend/main.py line 37 with your API key
echo.
echo Press Ctrl+C to stop the server
echo ════════════════════════════════════════════════════════
echo.
python main.py
