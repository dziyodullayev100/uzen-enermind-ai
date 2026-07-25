# 📜 EnerMind AI (UZEN) — Project Context & Session Guide

Bu fayl EnerMind AI (UZEN) loyihasi uchun har bir yangi AI sessiyasida (Claude, Antigravity va boshqalar) loyiha holatini darhol tushunish va qaysi bosqichdan davom etishni bilish uchun mo'ljallangan yo'riqnomadir.

---

## 🚀 Loyiha Qisqacha Tavsifi
**EnerMind AI (UZEN)** — Aqlli binolar, quyosh panellari va BESS batareya zaxiralarini energiya sarfini optimallashtirish, Machine Learning (Random Forest) yordamida 24 soatlik yuklamani prognoz qilish va peak shaving orqali tejamkorlikni ta'minlovchi Microservice platforma.

---

## 🛠️ Texnologiyalar Steki
* **Backend:** Python 3.11+, FastAPI, SQLAlchemy ORM, PostgreSQL (SQLite testlarda), Alembic migrations, Bcrypt, JWT (Access + Refresh Cookie).
* **AI Service:** Python, FastAPI, Scikit-Learn (RandomForestRegressor), Rule-based Anomaly Detector Engine.
* **Frontend:** React 19, Vite, TailwindCSS v4, Recharts, Lucide Icons, Vitest.
* **Orchestration:** Docker Compose, Nginx.

---

## 📊 Loyiha Bosqichlari va Holati (0% - 100%)

Below is the project progress tracker across 7 core phases:

- [x] **1. Loyiha Maqsadi va Ekosistema (0% - 15%):** Binolar, quyosh panellari va BESS batareyalari energiya balansi va biznes talablari to'liq belgilangan.
- [x] **2. Tizim Arxitekturasi va Mikroxizmatlar (15% - 40%):** FastAPI Backend (:8000), AI Service (:8001), React Frontend (:3000) va Postgres DB (:5432) Docker-compose orqali ajratilgan.
- [x] **3. Ma'lumotlar Bazasi va Sxema (40% - 60%):** User, Building, Device, EnergyReading va RefreshToken SQLAlchemy modellari va Alembic migratsiyalari to'liq joriy etilgan.
- [x] **4. Sun'iy Intelekt (AI/ML) Mikroxizmati (60% - 75%):** RandomForestRegressor 24h prognoz, Online Re-fit hamda HVAC Peak va Solar Surplus anomaliya detektori to'liq ishlamoqda.
- [x] **5. Frontend UI va Foydalanuvchi Tajribasi (75% - 90%):** Home Overview, Analytics (Recharts), Control Panel (Device Toggles) va Live/Demo Fallback (`services/api.js`) funksional.
- [x] **6. Xavfsizlik, Testlash va Yuklama (90% - 98%):** OAuth2 + JWT (Strict HS256), IDOR isolation, 234 ta avtomatlashtirilgan test (Backend 97%, AI 100%, Frontend 98%) va 50 worker load test (0% error rate).
- [x] **7. Yakuniy Xulosa va Rivojlantirish Istiqbollari (98% - 100%):** PROD-READY holatda. Keyingi rivojlantirish: Real-time MQTT/WebSocket streaming va XGBoost modellarini integratsiya qilish.

---

## ⚙️ Tezkor Ishga Tushirish va Test Buyruqlari

### 1. Docker Compose orqali barcha xizmatlarni ishga tushirish:
```bash
docker compose up -d --build
```

### 2. Backend Testlarini Yuritish:
```bash
cd backend
venv\Scripts\python.exe -m pytest tests
```

### 3. AI Service Testlarini Yuritish:
```bash
cd ai_service
venv\Scripts\python.exe -m pytest tests
```

### 4. Frontend Testlarini Yuritish:
```bash
cd frontend
npm test
```

---

## 📌 Har bir AI Sessiyasi Uchun Yo'riqnoma (Instructions for AI Agents)
1. **Holatni tekshirish:** Yangi sessiya boshlanganda doimo ushbu `CLAUDE.md` faylini o'qib chiging.
2. **Resilience qoidasi:** Frontend backend'ga bog'liq bo'lsa ham `isSystemLive()` va `mockDashboardData` fallback mantig'ini saqlab qoling.
3. **Security qoidasi:** Parollarni hech qachon hardcode qilmang. JWT tokenlarni va Refresh Token cookie mexanizmini buzmang.
4. **Testlash:** Har qanday o'zgarishdan so'ng mos keluvchi pytest yoki vitest buyruqlarini bajaring.
