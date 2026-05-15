// ============================================================
// main.js - Global JavaScript for Goal Tracker App
// ============================================================

document.addEventListener('DOMContentLoaded', function () {

    // --- Sidebar Toggle ---
    const menuToggle = document.getElementById('menu-toggle');
    if (menuToggle) {
        menuToggle.addEventListener('click', function (e) {
            e.preventDefault();
            document.getElementById('wrapper').classList.toggle('toggled');
        });
    }

    // --- Auto-dismiss Flash Alerts ---
    const alerts = document.querySelectorAll('.auto-dismiss');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.transition = 'opacity 0.5s';
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 500);
        }, 3000);
    });

    // --- Toast Notification Helper ---
    window.showToast = function (message, type = 'success') {
        const container = document.getElementById('toast-container');
        if (!container) return;
        const id = 'toast-' + Date.now();
        const icon = type === 'success' ? 'check-circle' : type === 'danger' ? 'times-circle' : 'info-circle';
        const html = `
            <div id="${id}" class="toast align-items-center text-white bg-${type} border-0 show mb-2" role="alert">
              <div class="d-flex">
                <div class="toast-body"><i class="fas fa-${icon} me-2"></i>${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
              </div>
            </div>`;
        container.insertAdjacentHTML('beforeend', html);
        setTimeout(() => {
            const t = document.getElementById(id);
            if (t) t.remove();
        }, 4000);
    };

    // --- Dark Mode Toggle ---
    const darkToggle = document.getElementById('darkModeToggle');
    if (darkToggle) {
        const saved = localStorage.getItem('darkMode') === 'true';
        if (saved) document.body.classList.add('dark-mode');
        darkToggle.checked = saved;

        darkToggle.addEventListener('change', function () {
            document.body.classList.toggle('dark-mode', this.checked);
            localStorage.setItem('darkMode', this.checked);
        });
    }

    // --- Animate cards on load ---
    document.querySelectorAll('.animate-up').forEach(function (el, i) {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        setTimeout(() => {
            el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            el.style.opacity = '1';
            el.style.transform = 'translateY(0)';
        }, 100 * i);
    });

    // --- Goal search filter ---
    const searchInput = document.getElementById('goalSearch');
    if (searchInput) {
        searchInput.addEventListener('input', function () {
            const query = this.value.toLowerCase();
            document.querySelectorAll('.goal-card').forEach(function (card) {
                const text = card.textContent.toLowerCase();
                card.closest('.col').style.display = text.includes(query) ? '' : 'none';
            });
        });
    }

    // --- Priority filter ---
    const priorityFilter = document.getElementById('priorityFilter');
    if (priorityFilter) {
        priorityFilter.addEventListener('change', function () {
            const val = this.value;
            document.querySelectorAll('.goal-card').forEach(function (card) {
                if (val === 'All' || card.dataset.priority === val) {
                    card.closest('.col').style.display = '';
                } else {
                    card.closest('.col').style.display = 'none';
                }
            });
        });
    }

    // --- Progress range display ---
    const progressRange = document.getElementById('progressRange');
    const progressDisplay = document.getElementById('progressDisplay');
    if (progressRange && progressDisplay) {
        progressRange.addEventListener('input', function () {
            progressDisplay.textContent = this.value + '%';
        });
    }
});

// --- AI Motivation Generator ---
function generateMotivation() {
    const btn = document.getElementById('generateBtn');
    const container = document.getElementById('motivationCard');
    if (btn) btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Generating...';

    fetch('/generate_motivation', { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (container) {
                container.innerHTML = `
                    <div class="card gradient-card animate-up p-4 text-center mb-3">
                        <i class="fas fa-lightbulb fa-3x mb-3 opacity-75"></i>
                        <p class="fs-5 fw-semibold mb-0">"${data.message}"</p>
                    </div>`;
            }
            if (btn) btn.innerHTML = '<i class="fas fa-magic me-2"></i>Generate Again';
        })
        .catch(() => {
            if (btn) btn.innerHTML = '<i class="fas fa-magic me-2"></i>Generate Motivation';
        });
}
