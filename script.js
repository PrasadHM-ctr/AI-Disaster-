/* script.js — vanilla JS for onboarding & analysis connected to backend */

(() => {
  // Page elements
  const pageLogin = document.getElementById('page-login');
  const pageLocation = document.getElementById('page-location');
  const pageDashboard = document.getElementById('page-dashboard');

  const loginForm = document.getElementById('login-form');
  const locationForm = document.getElementById('location-form');

  const backToLoginBtn = document.getElementById('back-to-login');
  const logoutBtn = document.getElementById('logout-btn');

  const userSummary = document.getElementById('user-summary');
  const riskBadge = document.getElementById('risk-badge');
  const riskScoreEl = document.getElementById('risk-score');
  const disasterTypeEl = document.getElementById('disaster-type');
  const disasterDesc = document.getElementById('disaster-desc');
  const tipsList = document.getElementById('tips-list');
  const analysisText = document.getElementById('analysis-text');
  const chartCanvas = document.getElementById('risk-chart');

  // Helpers
  function showPage(pageEl) {
    [pageLogin, pageLocation, pageDashboard].forEach(p => p.classList.remove('active'));
    pageEl.classList.add('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  function drawRiskChart(score) {
    const ctx = chartCanvas.getContext('2d');
    const w = chartCanvas.width;
    const h = chartCanvas.height;
    ctx.clearRect(0, 0, w, h);

    const centerX = w / 2;
    const centerY = h / 2;
    const radius = Math.min(w, h) * 0.32;
    const start = -Math.PI / 2;
    const riskFraction = Math.max(0, Math.min(1, score / 100));
    const end = start + riskFraction * Math.PI * 2;

    // background ring
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, Math.PI * 2);
    ctx.lineWidth = 24;
    ctx.strokeStyle = '#e6f2f8';
    ctx.stroke();

    // risk arc color based on band
    let color = '#a5d6a7';
    if (score >= 70) color = '#ef9a9a';
    else if (score >= 40) color = '#fff59d';

    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, start, end);
    ctx.lineWidth = 24;
    ctx.lineCap = 'round';
    ctx.strokeStyle = color;
    ctx.stroke();

    // center text
    ctx.font = '18px Inter, Arial';
    ctx.fillStyle = '#0f172a';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${score}%`, centerX, centerY);
  }

  function showResults(analysis) {
    userSummary.textContent = `${analysis.fullName} • ${analysis.location_summary}`;
    riskBadge.textContent = analysis.risk_level;
    riskBadge.className = `risk-badge risk-${analysis.risk_level.toLowerCase()}`;
    riskScoreEl.textContent = `Score: ${analysis.score}%`;
    disasterTypeEl.textContent = analysis.disaster_type;
    disasterDesc.textContent = analysis.disaster_desc;

    tipsList.innerHTML = '';
    analysis.tips.forEach(t => {
      const li = document.createElement('li');
      li.textContent = t;
      tipsList.appendChild(li);
    });

    analysisText.textContent = analysis.notes;
    drawRiskChart(analysis.score);
  }

  // =========================
  // Event Listeners
  // =========================


  // LOCATION FORM
  locationForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const city = locationForm.city.value.trim();
    const pincode = locationForm.pincode.value.trim();
    const gps = locationForm.gps.value.trim();

    if (!city && !pincode && !gps) {
      return alert('Please enter at least a city, pin code, or GPS coordinates.');
    }

    const user = JSON.parse(sessionStorage.getItem('adp_user') || '{}');

    try {
      const res = await fetch('/api/location', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        // ✅ backend expects flat structure with user_id
        body: JSON.stringify({ user_id: user.user_id, city, pincode, gps })
      });

      const data = await res.json();

      if (res.ok) {
        sessionStorage.setItem('adp_location', JSON.stringify(data));
        showResults(data);
        showPage(pageDashboard);
      } else {
        alert(data.error || 'Could not analyze location.');
      }
    } catch (err) {
      console.error(err);
      alert('Server error, please try again later.');
    }
  });

  // BACK BUTTON
  backToLoginBtn.addEventListener('click', () => {
    showPage(pageLogin);
  });

  // LOGOUT BUTTON
  logoutBtn.addEventListener('click', () => {
    sessionStorage.removeItem('adp_user');
    sessionStorage.removeItem('adp_location');
    loginForm.reset();
    locationForm.reset();
    riskBadge.textContent = '—';
    disasterTypeEl.textContent = '—';
    tipsList.innerHTML = '';
    analysisText.textContent = '—';
    showPage(pageLogin);
  });

  // Boot restore
  (function boot() {
    const user = JSON.parse(sessionStorage.getItem('adp_user') || 'null');
    const location = JSON.parse(sessionStorage.getItem('adp_location') || 'null');
    if (user && location) {
      fetch(`/api/analysis/${user.user_id}`)
        .then(res => res.json())
        .then(data => {
          if (data) {
            showResults(data);
            showPage(pageDashboard);
          }
        });
    } else if (user) {
      document.getElementById('fullName').value = user.fullName || '';
      document.getElementById('age').value = user.age || '';
      document.getElementById('contact').value = user.contact || '';
      showPage(pageLocation);
    } else {
      showPage(pageLogin);
    }
  })();
})();