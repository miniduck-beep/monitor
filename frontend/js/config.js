// API Configuration
const API_URL = 'http://100.121.222.76:8088';

// Helper function to get auth token
function getToken() {
    return localStorage.getItem('token');
}

// Helper function to check if user is logged in
function isLoggedIn() {
    return !!getToken();
}

// Helper function to logout
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('email');
    window.location.href = '../pages/login.html';
}

// Helper function to make authenticated requests
async function fetchWithAuth(url, options = {}) {
    const token = getToken();
    
    if (!token) {
        logout();
        return;
    }

    const headers = {
        ...options.headers,
        'Authorization': `Bearer ${token}`
    };

    const response = await fetch(url, { ...options, headers });

    if (response.status === 401) {
        logout();
        return;
    }

    return response;
}
