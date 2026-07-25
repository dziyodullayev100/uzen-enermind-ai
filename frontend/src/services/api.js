// EnerMind AI (UzEn) - API Client Service
// Connects Frontend UI Components directly to FastAPI Backend & AI Service

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || '/api';
const AI_SERVICE_URL = import.meta.env.VITE_AI_SERVICE_URL || '/api/ai';

// Live connection status tracker
let isBackendLive = false;

export const isSystemLive = () => isBackendLive;

// Token Management via localStorage
export const getToken = () => localStorage.getItem('uzen_access_token');
export const setToken = (token) => localStorage.setItem('uzen_access_token', token);
export const removeToken = () => localStorage.removeItem('uzen_access_token');

// Real Auth Login function -> POST /api/auth/login
// NOTE: Credentials must ALWAYS be supplied explicitly by the user.
// This function must never be called with default/hardcoded credentials.
export const loginUser = async (email, password) => {
  try {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const res = await fetch(`${BACKEND_URL}/auth/login`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData.toString()
    });

    if (res.ok) {
      const data = await res.json();
      setToken(data.access_token);
      isBackendLive = true;
      return { success: true, token: data.access_token };
    } else {
      const errorData = await res.json().catch(() => ({}));
      return { success: false, error: errorData.detail || 'Login yoki parol noto\'g\'ri' };
    }
  } catch (err) {
    console.warn('Backend auth offline, switching to demo mode.');
    isBackendLive = false;
    return { success: false, error: 'Backend server bilan ulanish mavjud emas' };
  }
};

// Attempt to refresh access_token using HttpOnly cookie (NO credentials stored/submitted)
export const attemptTokenRefresh = async () => {
  try {
    const res = await fetch(`${BACKEND_URL}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' }
    });
    if (res.ok) {
      const data = await res.json();
      setToken(data.access_token);
      isBackendLive = true;
      return true;
    }
  } catch (err) {
    console.warn('Refresh token request failed:', err);
  }
  return false;
};

// Logout User: revokes refresh token in DB/cookie and clears local token
export const logoutUser = async () => {
  try {
    await fetch(`${BACKEND_URL}/auth/logout`, {
      method: 'POST',
      credentials: 'include'
    });
  } catch (err) {
    // Ignore offline errors on logout
  }
  removeToken();
  isBackendLive = false;
  if (window.location.pathname !== '/splash' && window.location.pathname !== '/') {
    window.location.href = '/splash';
  }
};

// Centralized Fetch Wrapper with JWT Header Interceptor
// Security: Passwords are NEVER stored or auto-submitted.
// On 401 (expired/invalid token): attempts refresh via HttpOnly cookie.
// If refresh fails: clears token and redirects to login.
export const fetchWithAuth = async (url, options = {}) => {
  const token = getToken();

  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const fetchOptions = {
    credentials: 'include',
    ...options,
    headers
  };

  try {
    let res = await fetch(url, fetchOptions);

    // Handle 401 Unauthorized: token expired or invalid
    if (res.status === 401) {
      const refreshed = await attemptTokenRefresh();
      if (refreshed) {
        headers['Authorization'] = `Bearer ${getToken()}`;
        res = await fetch(url, { ...fetchOptions, headers });
      } else {
        removeToken();
        isBackendLive = false;
        if (window.location.pathname !== '/splash' && window.location.pathname !== '/') {
          window.location.href = '/splash';
        }
      }
    }

    if (res.ok) {
      isBackendLive = true;
    }
    return res;
  } catch (err) {
    isBackendLive = false;
    throw err;
  }
};

// Mock Fallback Data (used gracefully if local backend services are offline)
export const mockDashboardData = {
  overview: {
    currentLoadKw: 42.8,
    todayCostUzs: 145200,
    solarPowerKw: 18.4,
    gridPowerKw: 24.4,
    batteryPercent: 78,
    efficiencyScore: 92,
  },
  aiRecommendations: [
    {
      id: 1,
      title: "HVAC haroratini 1°C ga oshirish",
      description: "Pik soatlarda (14:00-17:00) havo sovutgich haroratini 23°C dan 24°C ga o'zgartirish orqali kuniga 18,500 so'm tejash mumkin.",
      potentialSavings: "18,500 so'm / kun",
      impact: "Yuqori",
      type: "hvac",
      applied: false
    },
    {
      id: 2,
      title: "Quyosh batareyasidan foydalanishni oshirish",
      description: "Soat 12:00 da batareyani to'liq zaryadlab, 18:00 dan keyin tarmoqdan foydalanishni 35% ga kamaytiring.",
      potentialSavings: "42,000 so'm / kun",
      impact: "O'rta",
      type: "solar",
      applied: false
    }
  ],
  devices: [
    { id: 1, name: "Sovitish tizimi (HVAC Chiller)", category: "HVAC", status: true, powerKw: 18.5, targetTemp: 23 },
    { id: 2, name: "Isitish tizimi (Kotyol A)", category: "HVAC", status: false, powerKw: 0.0, targetTemp: 18 },
    { id: 3, name: "Bino LED Yoritgichlar 1-Qavat", category: "Yoritish", status: true, powerKw: 4.2 },
    { id: 4, name: "Quyosh Inverteri #1 (Roof 50kW)", category: "Quyosh", status: true, powerKw: 18.4 },
    { id: 5, name: "BESS Batareya Zaxira Tizimi", category: "Batareya", status: true, powerKw: 15.0 },
  ]
};

// 1. Fetch Dashboard Overview KPIs -> GET /api/readings/summary
export const fetchDashboardData = async () => {
  try {
    const res = await fetchWithAuth(`${BACKEND_URL}/readings/summary`);
    if (res.ok) {
      const summary = await res.json();
      return {
        ...mockDashboardData,
        overview: {
          currentLoadKw: summary.current_load_kw,
          todayCostUzs: summary.today_cost_uzs,
          solarPowerKw: summary.solar_power_kw,
          gridPowerKw: summary.grid_power_kw,
          batteryPercent: 78,
          efficiencyScore: summary.efficiency_score,
        }
      };
    }
  } catch (err) {
    isBackendLive = false;
  }
  return mockDashboardData;
};

// 2. Fetch Devices -> GET /api/devices (Protected: Requires Authorization Bearer Token)
export const fetchDevices = async () => {
  try {
    const res = await fetchWithAuth(`${BACKEND_URL}/devices`);
    if (res.ok) {
      const devices = await res.json();
      return devices.map(d => ({
        id: d.id,
        name: d.name,
        category: d.category,
        status: d.is_active,
        powerKw: d.power_rating_kw,
        targetTemp: d.target_temp
      }));
    }
  } catch (err) {
    isBackendLive = false;
  }
  return mockDashboardData.devices;
};

// 3. Update Device Toggle State -> PATCH /api/devices/{id} (Protected: Requires Authorization Bearer Token)
export const updateDeviceState = async (deviceId, isActive, targetTemp = null) => {
  try {
    const body = { is_active: isActive };
    if (targetTemp !== null) {
      body.target_temp = targetTemp;
    }

    const res = await fetchWithAuth(`${BACKEND_URL}/devices/${deviceId}`, {
      method: 'PATCH',
      body: JSON.stringify(body)
    });

    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    isBackendLive = false;
    throw err;
  }
};

// 4. Fetch AI Recommendations -> POST /api/ai/recommendations
export const fetchAIRecommendations = async (buildingId = 1) => {
  try {
    const res = await fetch(`${AI_SERVICE_URL}/recommendations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        building_id: buildingId,
        readings_history: [
          { hour: 14, power_kw: 42.8, solar_kw: 18.4, temp_c: 28.0 }
        ]
      })
    });
    if (res.ok) {
      const aiRes = await res.json();
      return aiRes.recommendations.map(r => ({
        id: r.id,
        title: r.title,
        description: r.description,
        potentialSavings: r.potential_savings_uzs,
        impact: r.impact,
        type: r.type,
        applied: false
      }));
    }
  } catch (err) {
    // AI service optional offline handling
  }
  return mockDashboardData.aiRecommendations;
};

// 5. Fetch Hourly Analytics Trends -> GET /api/readings/hourly
export const fetchHourlyAnalytics = async (period = 'Kunlik') => {
  try {
    const res = await fetchWithAuth(`${BACKEND_URL}/readings/hourly?period=${encodeURIComponent(period)}`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn("Could not fetch hourly analytics, fallback.");
  }
  return {
    period,
    total_kwh: 1245,
    solar_share_pct: 43.5,
    peak_kw: 38.2,
    data: [
      { time: '00:00', grid: 12, solar: 0, forecast: 13 },
      { time: '03:00', grid: 9, solar: 0, forecast: 10 },
      { time: '06:00', grid: 15, solar: 2, forecast: 14 },
      { time: '09:00', grid: 28, solar: 12, forecast: 26 },
      { time: '12:00', grid: 22, solar: 24, forecast: 24 },
      { time: '15:00', grid: 25, solar: 18, forecast: 25 },
      { time: '18:00', grid: 35, solar: 5, forecast: 32 },
      { time: '21:00', grid: 26, solar: 0, forecast: 25 },
    ]
  };
};

// 6. Fetch Category Breakdown for Donut Chart -> GET /api/readings/categories
export const fetchCategoryBreakdown = async () => {
  try {
    const res = await fetchWithAuth(`${BACKEND_URL}/readings/categories`);
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.warn("Could not fetch category breakdown.");
  }
  return [
    { name: 'HVAC (Sovitish/Isitish)', value: 45, color: '#FF7A2F' },
    { name: 'Yoritish (LED)', value: 25, color: '#00AEDD' },
    { name: 'Quyosh', value: 18, color: '#FFA366' },
    { name: 'Batareya', value: 12, color: '#924B15' },
  ];
};
