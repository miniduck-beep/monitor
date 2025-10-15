// Check if user is logged in
if (!isLoggedIn()) {
    window.location.href = 'login.html';
}

// Display user email
document.getElementById('userEmail').textContent = localStorage.getItem('email');

// Load initial data
loadDashboard();

// Auto-refresh monitors every 30 seconds
setInterval(loadMonitors, 30000);

async function loadDashboard() {
    await Promise.all([
        loadSubscription(),
        loadMonitors(),
        loadPlans(),
        loadSettings()
    ]);
}

async function loadSubscription() {
    try {
        const response = await fetchWithAuth(`${API_URL}/api/subscriptions/my`);
        const data = await response.json();
        
        document.getElementById('currentPlan').textContent = data.plan.name;
        document.getElementById('planName').textContent = data.plan.name;
        
        const planDetails = `
            <ul>
                <li>📊 Мониторов: ${data.plan.limits.max_monitors}</li>
                <li>🌍 Локаций: ${data.plan.limits.max_locations}</li>
                <li>⏱️ Мин. интервал: ${data.plan.limits.min_interval}с</li>
                ${data.expires_at ? `<li>📅 Истекает: ${new Date(data.expires_at).toLocaleDateString()}</li>` : ''}
            </ul>
        `;
        document.getElementById('planDetails').innerHTML = planDetails;
    } catch (error) {
        console.error('Error loading subscription:', error);
    }
}

async function loadMonitors() {
    try {
        const response = await fetchWithAuth(`${API_URL}/api/monitors`);
        const data = await response.json();
        
        const monitors = data.monitors || [];
        
        // Update stats
        document.getElementById('totalMonitors').textContent = monitors.length;
        document.getElementById('upMonitors').textContent = monitors.filter(m => m.status === 'up').length;
        const downCount = monitors.filter(m => m.status === 'down').length;
        const warningCount = monitors.filter(m => m.status === 'warning').length;
        document.getElementById('downMonitors').textContent = downCount + warningCount;
        
        // Load detailed monitor data
        const monitorsWithDetails = await Promise.all(
            monitors.map(async (monitor) => {
                const uptime = await loadMonitorUptime(monitor.id);
                return { ...monitor, uptime };
            })
        );
        
        // Display monitors
        displayMonitors(monitorsWithDetails, 'monitorsList');
        displayMonitors(monitorsWithDetails.slice(0, 5), 'recentMonitors');
        
    } catch (error) {
        console.error('Error loading monitors:', error);
    }
}

async function loadMonitorUptime(monitorId) {
    try {
        const [uptime24h, uptime7d, uptime30d] = await Promise.all([
            fetchWithAuth(`${API_URL}/api/monitors/${monitorId}/uptime?hours=24`).then(r => r.json()),
            fetchWithAuth(`${API_URL}/api/monitors/${monitorId}/uptime?hours=168`).then(r => r.json()),
            fetchWithAuth(`${API_URL}/api/monitors/${monitorId}/uptime?hours=720`).then(r => r.json())
        ]);
        
        return { uptime24h, uptime7d, uptime30d };
    } catch (error) {
        return null;
    }
}

function formatResponseTime(ms) {
    if (!ms) return '-';
    if (ms < 100) return `<span class="response-time-badge fast">${Math.round(ms)}ms</span>`;
    if (ms < 500) return `<span class="response-time-badge normal">${Math.round(ms)}ms</span>`;
    return `<span class="response-time-badge slow">${Math.round(ms)}ms</span>`;
}

function formatUptime(percentage) {
    if (percentage === null || percentage === undefined) return '-';
    const value = percentage.toFixed(2);
    if (percentage >= 99.9) return `<span class="detail-value good">${value}%</span>`;
    if (percentage >= 95) return `<span class="detail-value warning">${value}%</span>`;
    return `<span class="detail-value bad">${value}%</span>`;
}

function formatLastCheck(lastCheck) {
    if (!lastCheck) return 'Никогда';
    const date = new Date(lastCheck);
    const now = new Date();
    const diffSeconds = Math.floor((now - date) / 1000);
    
    if (diffSeconds < 60) return `${diffSeconds}с назад`;
    if (diffSeconds < 3600) return `${Math.floor(diffSeconds / 60)}м назад`;
    if (diffSeconds < 86400) return `${Math.floor(diffSeconds / 3600)}ч назад`;
    return `${Math.floor(diffSeconds / 86400)}д назад`;
}

function getStatusEmoji(status) {
    switch(status) {
        case 'up': return '✅';
        case 'warning': return '⚠️';
        case 'down': return '❌';
        case 'paused': return '⏸️';
        default: return '⏳';
    }
}

function displayMonitors(monitors, containerId) {
    const container = document.getElementById(containerId);
    
    // Store monitors globally for edit function
    window.currentMonitors = monitors;
    
    if (monitors.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">🔍</div>
                <p>Нет мониторов</p>
                <button onclick="showCreateMonitorModal()" class="btn btn-primary">Создать первый монитор</button>
            </div>
        `;
        return;
    }
    
    container.innerHTML = monitors.map(monitor => {
        const statusClass = monitor.status || 'pending';
        const uptime = monitor.uptime;
        
        return `
            <div class="monitor-card status-${statusClass}">
                <div class="monitor-header">
                    <div class="monitor-info">
                        <h3>
                            ${getStatusEmoji(monitor.status)}
                            ${monitor.name}
                            <span class="status-badge ${statusClass}">${monitor.status || 'pending'}</span>
                        </h3>
                        <div class="monitor-target">${monitor.target}</div>
                    </div>
                    <div class="monitor-actions">
                        <button class="btn btn-sm btn-secondary" onclick="showEditMonitorModal(${monitor.id})" title="Редактировать">✏️</button>
                        ${monitor.status === 'paused' ? 
                            `<button class="btn btn-sm btn-primary" onclick="resumeMonitor(${monitor.id})" title="Возобновить">▶️</button>` :
                            `<button class="btn btn-sm btn-secondary" onclick="pauseMonitor(${monitor.id})" title="Пауза">⏸️</button>`
                        }
                        <button class="btn btn-sm btn-danger" onclick="deleteMonitor(${monitor.id})" title="Удалить">🗑️</button>
                    </div>
                </div>
                
                <div class="monitor-details">
                    <div class="detail-item">
                        <div class="detail-label">Status Code</div>
                        <div class="detail-value ${monitor.last_status_code && monitor.last_status_code < 300 ? 'good' : monitor.last_status_code < 400 ? 'warning' : 'bad'}">
                            ${monitor.last_status_code ? `HTTP ${monitor.last_status_code}` : '-'}
                        </div>
                    </div>
                    
                    <div class="detail-item">
                        <div class="detail-label">Response Time</div>
                        <div class="detail-value">
                            ${formatResponseTime(monitor.last_response_time)}
                        </div>
                    </div>
                    
                    <div class="detail-item">
                        <div class="detail-label">Last Check</div>
                        <div class="detail-value">
                            ${formatLastCheck(monitor.last_check)}
                        </div>
                    </div>
                    
                    <div class="detail-item">
                        <div class="detail-label">Type / Interval</div>
                        <div class="detail-value">
                            ${monitor.type.toUpperCase()} / ${monitor.interval}s
                        </div>
                    </div>
                </div>
                
                ${uptime ? `
                    <div class="uptime-bars">
                        <div class="uptime-bar">
                            <div class="uptime-bar-label">24 hours</div>
                            <div class="uptime-bar-value">${formatUptime(uptime.uptime24h?.uptime_percentage)}</div>
                        </div>
                        <div class="uptime-bar">
                            <div class="uptime-bar-label">7 days</div>
                            <div class="uptime-bar-value">${formatUptime(uptime.uptime7d?.uptime_percentage)}</div>
                        </div>
                        <div class="uptime-bar">
                            <div class="uptime-bar-label">30 days</div>
                            <div class="uptime-bar-value">${formatUptime(uptime.uptime30d?.uptime_percentage)}</div>
                        </div>
                    </div>
                ` : ''}
                
                ${monitor.last_error_message ? `
                    <div class="error-message">
                        ❌ ${monitor.last_error_message}
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

async function loadPlans() {
    try {
        const response = await fetch(`${API_URL}/api/subscriptions/plans`);
        const plans = await response.json();
        
        const pricingGrid = document.querySelector('#subscription-section .pricing-grid');
        pricingGrid.innerHTML = plans.map(plan => `
            <div class="pricing-card ${plan.name === 'Standard' ? 'featured' : ''}">
                ${plan.name === 'Standard' ? '<div class="badge">Популярный</div>' : ''}
                <div class="pricing-header">
                    <h3>${plan.name}</h3>
                    <div class="price">
                        <span class="currency">$</span>
                        <span class="amount">${plan.price_usdt}</span>
                        <span class="period">/месяц</span>
                    </div>
                </div>
                <ul class="pricing-features">
                    <li>✅ До ${plan.limits.max_monitors} мониторов</li>
                    <li>✅ ${plan.limits.max_locations} ${plan.limits.max_locations === 1 ? 'локация' : 'локаций'}</li>
                    <li>✅ Проверка каждые ${plan.limits.min_interval}с</li>
                </ul>
                ${plan.price_usdt > 0 ? 
                    '<button class="btn btn-primary btn-block" disabled>Скоро</button>' :
                    '<button class="btn btn-secondary btn-block" disabled>Текущий план</button>'
                }
            </div>
        `).join('');
    } catch (error) {
        console.error('Error loading plans:', error);
    }
}

function showSection(sectionName) {
    // Hide all sections
    document.querySelectorAll('.content-section').forEach(section => {
        section.classList.remove('active');
    });
    
    // Remove active class from all nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Show selected section
    document.getElementById(`${sectionName}-section`).classList.add('active');
    
    // Add active class to clicked nav item
    if (event && event.target) {
        event.target.classList.add('active');
    }
}

function showCreateMonitorModal() {
    document.getElementById('createMonitorModal').classList.add('active');
}

function closeModal() {
    document.getElementById('createMonitorModal').classList.remove('active');
}

// Handle create monitor form
document.getElementById('createMonitorForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const monitorData = {
        name: formData.get('name'),
        type: formData.get('type'),
        target: formData.get('target'),
        interval: parseInt(formData.get('interval')),
        locations: ['default']
    };
    
    try {
        const response = await fetchWithAuth(`${API_URL}/api/monitors`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(monitorData)
        });
        
        if (response.ok) {
            closeModal();
            e.target.reset();
            await loadMonitors();
            alert('Монитор успешно создан!');
        } else {
            const error = await response.json();
            alert(error.detail || 'Ошибка создания монитора');
        }
    } catch (error) {
        alert('Ошибка подключения к серверу');
    }
});

async function pauseMonitor(id) {
    try {
        const response = await fetchWithAuth(`${API_URL}/api/monitors/${id}/pause`, {
            method: 'POST'
        });
        
        if (response.ok) {
            await loadMonitors();
        }
    } catch (error) {
        alert('Ошибка приостановки монитора');
    }
}

async function resumeMonitor(id) {
    try {
        const response = await fetchWithAuth(`${API_URL}/api/monitors/${id}/resume`, {
            method: 'POST'
        });
        
        if (response.ok) {
            await loadMonitors();
        }
    } catch (error) {
        alert('Ошибка возобновления монитора');
    }
}

async function deleteMonitor(id) {
    if (!confirm('Вы уверены, что хотите удалить этот монитор?')) {
        return;
    }
    
    try {
        const response = await fetchWithAuth(`${API_URL}/api/monitors/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok || response.status === 204) {
            await loadMonitors();
        }
    } catch (error) {
        alert('Ошибка удаления монитора');
    }
}

async function loadSettings() {
    try {
        const response = await fetchWithAuth(`${API_URL}/api/auth/me`);
        const user = await response.json();
        
        document.getElementById('notificationEmail').value = user.notification_email || user.email;
        document.getElementById('telegramChatId').value = user.telegram_chat_id || '';
        document.getElementById('notifyOnDown').checked = user.notify_on_down !== false;
        document.getElementById('notifyOnUp').checked = user.notify_on_up !== false;
    } catch (error) {
        console.error('Error loading settings:', error);
    }
}

// Handle settings form
document.getElementById('settingsForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const settingsData = {
        notification_email: document.getElementById('notificationEmail').value,
        telegram_chat_id: document.getElementById('telegramChatId').value || null,
        notify_on_down: document.getElementById('notifyOnDown').checked,
        notify_on_up: document.getElementById('notifyOnUp').checked
    };
    
    try {
        const response = await fetchWithAuth(`${API_URL}/api/auth/settings`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(settingsData)
        });
        
        if (response.ok) {
            document.getElementById('settingsSuccess').textContent = 'Настройки сохранены!';
            document.getElementById('settingsSuccess').style.display = 'block';
            document.getElementById('settingsError').style.display = 'none';
            setTimeout(() => {
                document.getElementById('settingsSuccess').style.display = 'none';
            }, 3000);
        } else {
            const error = await response.json();
            document.getElementById('settingsError').textContent = error.detail || 'Ошибка сохранения';
            document.getElementById('settingsError').style.display = 'block';
            document.getElementById('settingsSuccess').style.display = 'none';
        }
    } catch (error) {
        document.getElementById('settingsError').textContent = 'Ошибка подключения к серверу';
        document.getElementById('settingsError').style.display = 'block';
        document.getElementById('settingsSuccess').style.display = 'none';
    }
});

// Close modal on outside click
window.onclick = function(event) {
    const modal = document.getElementById('createMonitorModal');
    if (event.target === modal) {
        closeModal();
    }
}

async function testNotification(channel) {
    const channelName = channel === 'email' ? 'Email' : 'Telegram';
    
    // Check if the field is filled
    if (channel === 'email') {
        const email = document.getElementById('notificationEmail').value;
        if (!email) {
            alert('Пожалуйста, укажите email для уведомлений');
            return;
        }
    } else if (channel === 'telegram') {
        const chatId = document.getElementById('telegramChatId').value;
        if (!chatId) {
            alert('Пожалуйста, укажите Telegram Chat ID');
            return;
        }
    }
    
    try {
        const response = await fetchWithAuth(`${API_URL}/api/auth/test-notification?channel=${channel}`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (response.ok && result.success) {
            alert(`✅ ${result.message}`);
        } else {
            alert(`⚠️ ${result.message || result.detail || 'Ошибка отправки'}`);
        }
    } catch (error) {
        console.error('Error sending test notification:', error);
        alert(`❌ Ошибка отправки тестового уведомления на ${channelName}`);
    }
}

function showEditMonitorModal(monitorId) {
    // Find monitor data
    const monitors = window.currentMonitors || [];
    const monitor = monitors.find(m => m.id === monitorId);
    
    if (!monitor) {
        alert('Монитор не найден');
        return;
    }
    
    // Fill form with current values
    document.getElementById('editMonitorId').value = monitor.id;
    document.getElementById('editName').value = monitor.name;
    document.getElementById('editType').value = monitor.type;
    document.getElementById('editTarget').value = monitor.target;
    document.getElementById('editInterval').value = monitor.interval;
    
    // Show modal
    document.getElementById('editMonitorModal').classList.add('active');
}

function closeEditModal() {
    document.getElementById('editMonitorModal').classList.remove('active');
}

// Handle edit monitor form (with setTimeout to ensure DOM is ready)
setTimeout(() => {
    const editForm = document.getElementById('editMonitorForm');
    if (editForm) {
        editForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            console.log('Edit form submitted');
            
            const monitorId = document.getElementById('editMonitorId').value;
            const monitorData = {
                name: document.getElementById('editName').value,
                type: document.getElementById('editType').value,
                target: document.getElementById('editTarget').value,
                interval: parseInt(document.getElementById('editInterval').value)
            };
            
            console.log('Updating monitor', monitorId, monitorData);
            
            try {
                const response = await fetchWithAuth(`${API_URL}/api/monitors/${monitorId}`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(monitorData)
                });
                
                if (response.ok) {
                    closeEditModal();
                    await loadMonitors();
                    alert('✅ Монитор успешно обновлен!');
                } else {
                    const error = await response.json();
                    alert(error.detail || 'Ошибка обновления монитора');
                }
            } catch (error) {
                console.error('Update error:', error);
                alert('Ошибка подключения к серверу');
            }
        });
        console.log('Edit form listener attached');
    } else {
        console.error('editMonitorForm not found in DOM');
    }
}, 100);
