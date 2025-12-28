// Dynamically set API URL based on current hostname to ensure cookies work (avoid 127.0.0.1 vs localhost mismatch)
const BASE_API = window.location.hostname === '127.0.0.1'
    ? "http://127.0.0.1:5000"
    : "http://localhost:5000";

const API_URL = `${BASE_API}/predict`;
const USER_INFO_URL = `${BASE_API}/user_info`;
const LOGOUT_URL = `${BASE_API}/logout`;

const symptomsInput = document.getElementById('symptomsInput');
const predictBtn = document.getElementById('predictBtn');
const resultsSection = document.getElementById('resultsSection');
const predictionsList = document.getElementById('predictionsList');
const errorMsg = document.getElementById('errorMsg');

document.addEventListener('DOMContentLoaded', async () => {
    // Check auth status only on index.html or if needed. 
    // Actually consistent navbar is good.
    // Ensure we don't auto-redirect incorrectly.

    const isLoginPage = window.location.pathname.includes('login.html');
    const isRegisterPage = window.location.pathname.includes('register.html');

    try {
        const res = await fetch(USER_INFO_URL, { credentials: 'include' });
        if (res.ok) {
            const data = await res.json();
            renderNav(data.is_logged_in, data.username);

            // If on login/register page and ALREADY logged in, redirect to index
            if (data.is_logged_in && (isLoginPage || isRegisterPage)) {
                window.location.href = 'index.html';
            }

            // Guest popup logic only on index
            if (!data.is_logged_in && !isLoginPage && !isRegisterPage) {
                // checking specifically for home page context if needed, but app.js is generic
                // Let's safe guard guest modal to only appear on index
                if (window.location.pathname.endsWith('/') || window.location.pathname.includes('index.html')) {
                    checkAndShowGuestModal();
                }
            }
        } else {
            renderNav(false);
            if (!isLoginPage && !isRegisterPage && (window.location.pathname.endsWith('/') || window.location.pathname.includes('index.html'))) {
                checkAndShowGuestModal();
            }
        }
    } catch (e) {
        console.error("Auth check failed", e);
        renderNav(false);
    }

    // Modal Skip Logic
    const skipBtn = document.getElementById('skipModalBtn');
    if (skipBtn) {
        skipBtn.addEventListener('click', () => {
            const modal = document.getElementById('guestModal');
            if (modal) modal.classList.remove('show');
            sessionStorage.setItem('guest_popup_shown', 'true');
        });
    }
});

function checkAndShowGuestModal() {
    // Only show if haven't shown this session
    if (!sessionStorage.getItem('guest_popup_shown')) {
        const modal = document.getElementById('guestModal');
        if (modal) {
            // Small delay for smooth entrance
            setTimeout(() => {
                modal.classList.add('show');
            }, 500);
        }
    }
}

function renderNav(isLoggedIn, username) {
    const header = document.querySelector('header');

    // Remove old nav/panel if exists
    const existingNav = header.querySelector('.nav-container');
    if (existingNav) existingNav.remove();
    const existingPanel = header.querySelector('.user-panel');
    if (existingPanel) existingPanel.remove();

    const panel = document.createElement('div');

    if (isLoggedIn) {
        panel.className = 'user-panel';
        panel.innerHTML = `
            <div style="display:flex; align-items:center;">
                <img src="avatar.png" class="user-avatar" alt="User">
                <span style="margin-left:5px;">Hello, <b>${username}</b></span>
            </div>
            <button id="toggleHistory" class="history-btn">History</button>
            <a href="#" id="logoutBtn" class="nav-link" style="font-size:0.9rem;">Sign Out</a>
        `;
        header.appendChild(panel);

        // Logout Logic
        document.getElementById('logoutBtn').addEventListener('click', async (e) => {
            e.preventDefault();
            try {
                await fetch(LOGOUT_URL, { method: 'POST', credentials: 'include' });
                window.location.reload();
            } catch (err) {
                console.error("Logout failed", err);
                window.location.reload();
            }
        });

        // Sidebar Logic
        const sidebar = document.getElementById('historySidebar');
        const toggleBtn = document.getElementById('toggleHistory');
        const closeBtn = document.getElementById('closeSidebar');

        if (sidebar && toggleBtn && closeBtn) {
            toggleBtn.addEventListener('click', () => {
                sidebar.classList.add('open');
                loadSidebarHistory();
            });

            closeBtn.addEventListener('click', () => {
                sidebar.classList.remove('open');
            });
        }

    } else {
        // Guest: specific links in header or nav-container
        panel.className = 'nav-container';
        panel.innerHTML = `
            <a href="login.html" class="nav-link">Login</a>
            <a href="register.html" class="nav-link">Register</a>
        `;
        header.appendChild(panel);
    }
}

async function loadSidebarHistory() {
    const list = document.getElementById('sidebarHistoryList');
    if (!list) return;
    list.innerHTML = '<p style="color:#94a3b8; text-align:center;">Loading...</p>';

    try {
        const res = await fetch(`${BASE_API}/history`, { credentials: 'include' });
        const data = await res.json();
        list.innerHTML = '';

        if (!data || data.length === 0) {
            list.innerHTML = '<p style="color:#94a3b8; text-align:center;">No history yet.</p>';
            return;
        }

        // Add Clear History Button
        const clearBtn = document.createElement('button');
        clearBtn.className = 'clear-history-btn';
        clearBtn.innerText = 'Clear All History';
        clearBtn.onclick = async () => {
            if (confirm("Are you sure you want to clear your history?")) {
                try {
                    const delRes = await fetch(`${BASE_API}/history`, { method: 'DELETE', credentials: 'include' });
                    if (delRes.ok) {
                        loadSidebarHistory(); // Reload to show empty
                    } else {
                        alert("Failed to clear history.");
                    }
                } catch (e) {
                    alert("Connection error.");
                }
            }
        };
        list.appendChild(clearBtn);

        data.forEach(item => {
            const card = document.createElement('div');
            card.className = 'glass-card prediction-card';
            card.style.display = 'block';
            card.style.padding = '1rem';
            card.innerHTML = `
                <div style="display:flex; justify-content:space-between; margin-bottom:0.5rem;">
                    <span class="disease-name" style="font-size:1rem;">${item.prediction}</span>
                    <span style="color:var(--accent); font-size:0.9rem;">${(item.confidence * 100).toFixed(0)}%</span>
                </div>
                <p style="color:var(--text-muted); font-size:0.8rem; margin-bottom:0.3rem;">${item.symptoms.substring(0, 50)}${item.symptoms.length > 50 ? '...' : ''}</p>
                 <p style="color:var(--text-muted); font-size:0.7rem; text-align:right;">${new Date(item.date).toLocaleDateString()}</p>
            `;
            list.appendChild(card);
        });
    } catch (e) {
        list.innerHTML = '<p style="color:red; text-align:center;">Failed to load.</p>';
    }
}

if (predictBtn) {
    predictBtn.addEventListener('click', async () => {
        const symptoms = symptomsInput.value;

        // Reset UI
        errorMsg.classList.add('hidden');
        resultsSection.classList.add('hidden');
        predictionsList.innerHTML = '';

        if (!symptoms.trim()) {
            showError("Please enter some symptoms first.");
            return;
        }

        predictBtn.innerText = "Analyzing...";
        predictBtn.disabled = true;

        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ symptoms: symptoms }),
                credentials: 'include'
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Failed to get prediction");
            }

            displayResults(data.predictions);

            // Live Update History if logged in (only if history toggle exists)
            if (document.getElementById('toggleHistory') && typeof loadSidebarHistory === 'function') {
                loadSidebarHistory();
            }

        } catch (err) {
            showError(err.message);
        } finally {
            predictBtn.innerText = "Analyze Symptoms";
            predictBtn.disabled = false;
        }
    });
}

function displayResults(predictions) {
    if (!predictions || predictions.length === 0) {
        showError("No matching diseases found.");
        return;
    }

    resultsSection.classList.remove('hidden');

    predictions.forEach(([disease, score]) => {
        const percentage = (score * 100).toFixed(1);

        const card = document.createElement('div');
        card.className = 'prediction-card';
        card.innerHTML = `
            <span class="disease-name">${disease}</span>
            <div style="display:flex; align-items:center;">
                <span class="score-text">${percentage}%</span>
                <div class="confidence-bar-bg">
                    <div class="confidence-bar-fill" style="width: ${percentage}%"></div>
                </div>
            </div>
        `;
        predictionsList.appendChild(card);
    });
}

function showError(msg) {
    errorMsg.innerText = msg;
    errorMsg.classList.remove('hidden');
}
