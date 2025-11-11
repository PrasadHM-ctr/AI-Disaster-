@echo off
echo ╔════════════════════════════════════════════════════════╗
echo ║                                                        ║
echo ║   🌍 Starting Final GPS Disaster Predictor 🌍         ║
echo ║                                                        ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo 🚀 Starting Python GPS Backend Server...
echo.

cd backend
start "Python GPS Server" py realtime_gps.py

echo.
echo ⏳ Waiting for server to start...
timeout /t 5 /nobreak >nul

echo.
echo ✅ Server should be starting!
echo.
echo ════════════════════════════════════════════════════════
echo.
echo 🌐 Opening your browser...
echo.
echo 📍 Main App: http://127.0.0.1:8000/test
echo.
echo ════════════════════════════════════════════════════════
echo.

timeout /t 2 /nobreak >nul
start index-complete.html

echo.
echo ✅ DONE! Your browser should open automatically.
echo.
echo 💡 If browser doesn't open, manually open:
echo    index-complete.html
echo.
echo 🛑 To stop the server, close the Python window
echo.
pause
