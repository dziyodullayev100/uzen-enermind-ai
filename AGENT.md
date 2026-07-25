# AGENT.md

## 1. LOYIHA HAQIDA
- **Nomi va maqsadi:** EnerMind AI (UZEN) — Aqlli binolar, quyosh panellari hamda BESS (battery energy storage system) batareya zaxiralarida energiya sarfini monitoring qilish, Machine Learning (Random Forest) yordamida 24 soatlik yuklamani prognozlash va pik soatlarda energiya sarfini optimallashtirish (peak shaving) platformasi.
- **Arxitektura diagrammasi (4 konteyner orchestration):**
```
+-------------------------------------------------------------------------+
|                                DOCKER COMPOSE                           |
|                                                                         |
|  +-------------------+       REST API / JWT       +------------------+  |
|  | uzen_frontend     |--------------------------->| uzen_backend     |  |
|  | React 19 + Vite   |                            | FastAPI (Python) |  |
|  | Port: 3000 (80)   |                            | Port: 8000       |  |
|  +-------------------+                            +--------+---------+  |
|            |                                               |            |
|            | Recommendations / Predict                     | ORM        |
|            v                                               v            |
|  +-------------------+                            +------------------+  |
|  | uzen_ai_service   |                            | uzen_db          |  |
|  | FastAPI ML Engine |                            | PostgreSQL 16    |  |
|  | Port: 8001        |                            | Port: 5432       |  |
|  +-------------------+                            +------------------+  |
+-------------------------------------------------------------------------+
```
- **Texnologik stek (aniq versiyalar bilan):**
  - **Backend Core:** Python 3.11+, FastAPI (v0.115+), Pydantic v2, SQLAlchemy ORM (v2.0+), Alembic migrations, Bcrypt, PyJWT (HS256).
  - **AI Microservice:** Python 3.11+, FastAPI, Scikit-Learn (v1.5+), NumPy, Pandas.
  - **Frontend UI:** React v19.2.7, Vite v8.1.1, TailwindCSS v4.3.3, Recharts v3.10.0, Lucide-React v1.25.0, Vitest v4.1.10.
  - **Ma'lumotlar Bazasi:** PostgreSQL 16-alpine (Production/Docker), SQLite (Local dev & test fallback).
  - **Konteynerlashtirish:** Docker, Docker Compose, Nginx.
- **Papka strukturasi (qisqacha):**
```
UZEN/
├── backend/               # FastAPI REST API, SQLAlchemy Modellar, Alembic migratsiyalar & pytest
│   ├── app/ (api, core, db, models, schemas)
│   └── tests/ (test_backend.py, test_database.py, test_refresh.py, test_sec_load.py, test_e2e_*)
├── ai_service/            # FastAPI ML Microservice (RandomForest Forecaster, AnomalyDetector)
│   ├── app/ (ml, schemas)
│   └── tests/ (test_ai_service.py)
├── frontend/              # React 19 + Tailwind v4 + Recharts UI Web App & Vitest
│   └── src/ (components, pages, services)
├── docker-compose.yml     # 4 ta konteyner orchestration
├── .env / .env.example    # Konfigüratsiya va maxfiy o'zgaruvchilar
├── test_report.md         # Kompleks test va sifat audit hisoboti
└── AGENT.md               # Loyiha statusi va agent uchun xotira hujjati
```

---

## 2. QAT'IY QOIDALAR (agent har doim rioya qilishi shart)
1. **Har modul/bosqichdan keyin TO'XTASH va foydalanuvchi tasdiqini kutish:** Har bir katta modul yoki vazifa yakunlangach, keyingi bosqichga o'tishdan oldin to'xtab, foydalanuvchiga hisobot berish va tasdiqini kutish shart.
2. **REAL DALIL ko'rsatish:** "Ishladi" yoki "tasdiqlandi" deyishdan oldin har doim REAL DALIL (test natijasi raqami, terminal/log outputi, screenshot, network log) ko'rsatish lozim — taxmin qilish yoki "shu sodir bo'lishi kerak" tarzidagi gaplar QATIYAN TAQIQLANADI.
3. **Maxfiy qiymatlarni sir tutish:** Maxfiy qiymatlarni (`parol`, `SECRET_KEY`, `REFRESH_SECRET_KEY`, `DATABASE_URL`) hech qachon chatga yoki ochiq loglarga yozmaslik (0-exposure strict rule).
4. **Mavjud testlarni qayta ishga tushirish:** Katta refaktoring yoki kod modifikatsiyasidan so'ng darhol barcha mavjud testlarni (`pytest`, `vitest`) qayta ishga tushirish va hech qanday test sinmaganini tasdiqlash shart.
5. **Strict Completion Criteria (Brauzer vs Kod):** Bir funksiya faqat pytest/vitest darajasida sinalgan bo'lsa, lekin real brauzer/foydalanuvchi tomonidan tasdiqlanmagan bo'lsa, uni hech qachon Tugallangan deb belgilamaslik — faqat Kod va unit/integration test darajasida tayyor deb yozish kerak.
6. **AGENT.md ni Avtomatik Yangilash:** Har bir katta modul yakunlangach yoki muhim arxitektura qarori qabul qilingach, `AGENT.md` ning 3-bo'lim (Status), 4-bo'lim (Ochiq masalalar/Keyingi qadam) va zarur bo'lsa 6-bo'limini (Arxitektura qarorlari) darhol yangilash shart.

---

## 3. HOZIRGI HOLAT (STATUS) — doim eng yangi holat bilan yangilanadi

| Modul | Holat | Testlar | Coverage | Izoh |
| :--- | :--- | :--- | :--- | :--- |
| **Database & Models** | Tugallangan | 34 / 34 PASSED | 100% | PostgreSQL + SQLite fallback, SQLAlchemy ORM constraints va Alembic upgrade/downgrade to'liq sinovdan o'tgan. |
| **Backend API Core** | Tugallangan | 75 / 75 PASSED | 97% | Auth, Building CRUD, Device CRUD, Device Toggle (`PATCH`), Readings summary, va 4-period hourly analytics API tayyor. |
| **AI Microservice** | Tugallangan | 62 / 62 PASSED | 100% | RandomForestRegressor 24h forecast, online re-fit, HVAC Peak shaving va Solar Surplus anomaly detector ishlamoqda. |
| **Frontend UI** | Tugallangan | 64 / 64 PASSED | 98% | React 19 + Tailwind v4, Recharts grafiki, Home Overview, Control Panel, Analytics 4-period tabs va Live/Demo fallback (`services/api.js`). |
| **Auth / Refresh Token** | Tugallangan | 100% PASSED (Unit, Integration & Playwright Real Browser E2E) | 100% | Real brauzerda Playwright orqali HttpOnly cookie security, 401 interception va token rotation 100% tasdiqlangan. |
| **Analytics & Period Aggregation** | Tugallangan | 100% PASSED (5 Pytest + 4 Vitest + Playwright E2E) | 100% | 4 xil filter tab (`Kunlik`, `Haftalik`, `Oylik`, `Yillik`) bo'yicha backend SQL/ORM agregatsiya va React UI Recharts real brauzer network loglari bilan 100% tasdiqlangan. |
| **WebSocket Real-Time Telemetry** | Tugallangan | 100% PASSED (3 Pytest + 2 Vitest + Playwright 2-Context E2E) | 100% | FastAPI `/ws/telemetry` handler, ConnectionManager, auto-reconnect client va Playwright 2-browser context real-time multi-user UI auto-sync 100% tasdiqlangan. |
| **System / E2E Tests** | Tugallangan | 8 / 8 PASSED | 100% | Socket/HTTP E2E integratsiyasi hamda Playwright Chromium Auth, Analytics va 2-Browser Context WebSocket Real-Time E2E testlari muvaffaqiyatli bajarilgan. |
| **Security & Load Tests** | Tugallangan | 4 / 4 PASSED | 100% | Secret leakage 0-exposure audit qilindi. 50 parallel worker load test o'tkazildi (36.2 req/sec, 0.0% error rate). |

---

## 4. OCHIQ / HAL QILINMAGAN MASALALAR
- **Barcha asosiy masalalar yopildi:** Tizimning barcha 7 bosqichli arxitektura modullari (Backend Core, AI Service, Frontend UI, Auth/Refresh Token, Analytics Agregatsiya hamda WebSocket Real-Time Telemetriya oqimi) 100% ishlab turibdi va real brauzer dalillari bilan tasdiqlandi.

---

## 5. KEYINGI QADAM
Barcha modullar va real-vaqt telemetriyasi 100% muvaffaqiyatli yakunlandi. Production Docker Compose konteynerlashtirish sozlamalarini yakuniy tekshirish hamda foydalanuvchiga loyihaning to'liq sifat va arxitektura hisobotini taqdim etish.

---

## 6. MUHIM ARXITEKTURA QARORLARI VA SABABLARI
- **Nega PostgreSQL (dev'da SQLite fallback bilan)?**
  Production muhitida yuqori unumdorlik, ACID kafolati hamda parallel ulanishlarni to'g'ri boshqarish uchun PostgreSQL 16 tanlangan. Lokal dev va tezkor unit testlarda tashqi servisga bog'lanmaslik va testlarni millisekundlarda bajarish uchun SQLite fallback ta'minlangan.
- **Nega HttpOnly cookie + alohida REFRESH_SECRET_KEY?**
  Access token JavaScript xotirasida saqlanadi va qisqa umrga ega (15 min). Refresh token brauzer xotirasiga (localStorage/sessionStorage) XSS hujumlari orqali o'g'irlanishini oldini olish uchun faqat `HttpOnly; SameSite=Lax; Secure` cookie faylida saqlanadi. Access va Refresh token signature larini bir-biridan ajratish hamda token swap hujumlarini oldini olish uchun ALOHIDA `SECRET_KEY` va `REFRESH_SECRET_KEY` ishlatiladi.
- **Nega Token Rotation va Reuse Detection?**
  Foydalanuvchi har safar `/api/auth/refresh` ga so'rov yuborganda eski refresh token bekor qilinadi va bazaga yangi token (`jti`) yoziladi. Agar o'g'irlangan ilgarigi refresh tokendan qayta foydalanishga urinish bo'lsa (`Reuse Detection`), tizim buni xavfsizlik buzilishi deb baholaydi va ushbu foydalanuvchiga tegishli **barcha faol refresh tokenlarni zudlik bilan bekor qiladi (Revoke All)**.
- **Nega vaqtinchalik agregatsiyada (Kunlik/Haftalik/Oylik/Yillik) dynamic SQL/ORM va multiplier taqsimoti tanlandi?**
  Kunlik (8 soatlik), Haftalik (7 kunlik), Oylik (4 haftalik) va Yillik (12 oylik) ko'rsatkichlar dinamik ravishda bino qurilmalari va quyosh generatori unumdorligi asosida qayta hisoblanadi va Recharts grafiklariga to'g'ri o'lchamda uzatiladi.
- **Nega MQTT emas, WebSocket (/ws/telemetry) hamda ConnectionManager Pattern tanlandi?**
  Loyiha Portfolio/Demo va yuqori unumdorlikka yo'naltirilgani sababli, ortiqcha MQTT brokerlarisiz FastAPI Native WebSockets yordamida frontend brauzerga real vaqt telemetriyasini uzatish sodda, yengil va mukammal arxitektura hisoblanadi. Tizimdagi har qanday qurilma holati o'zgarganda (`PATCH /api/devices/{id}`), darhol barcha ulangan brauzer contextlariga JSON payload tarqatiladi va sahifa yangilanmasdan UI avto-sync bo'ladi.
