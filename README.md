# ⚡ EnerMind AI (UzEn) — Enterprise B2B Smart Energy Monitoring & AI Optimization Platform

[![Production Security Audit](https://img.shields.io/badge/Security_Audit-100%25_PASSED-brightgreen.svg)]()
[![Automated Test Suite](https://img.shields.io/badge/Tests-234%2B_PASSED-blue.svg)]()
[![License](https://img.shields.io/badge/License-MIT-green.svg)]()
[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)]()
[![React](https://img.shields.io/badge/React-19.2-61DAFB?logo=react)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)]()
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)]()

**EnerMind AI (UzEn)** is an enterprise B2B smart energy monitoring, peak shaving, and real-time telemetry management platform. It enables commercial smart buildings, solar panel arrays, and Battery Energy Storage Systems (BESS) to optimize energy usage, forecast 24-hour load demands using Machine Learning, and synchronize telemetry across multi-user browser sessions in real-time.

---

## 🏗️ System Architecture

The platform is designed around a microservices architecture orchestrated via Docker Compose, isolated behind an Nginx SSL Reverse Proxy:

```mermaid
graph TD
    Client["🌐 Client Browsers (React 19 SPA)"]
    Proxy["🔒 Nginx Reverse Proxy / SSL Termination (Port 80 / 443)"]
    Backend["⚡ FastAPI Core Backend (Port 8000 - Isolated)"]
    AIService["🤖 AI Prediction & Anomaly Microservice (Port 8001 - Isolated)"]
    Database[("🗄️ PostgreSQL 16 DB (Port 5432 - Isolated)")]
    WebSocket["📡 Real-Time Telemetry Stream (/ws/telemetry)"]

    Client -->|HTTPS / Port 443| Proxy
    Proxy -->|Internal Proxy| Client
    Proxy -->|REST API /api/| Backend
    Proxy -->|WebSocket /ws/| WebSocket
    Backend -->|SQLAlchemy ORM| Database
    Client -->|Predict / Recommend| AIService
    Backend -->|Broadcast State Changes| WebSocket
    WebSocket -->|Real-Time UI Sync| Client
```

---

## 🛠️ Technology Stack

| Layer | Technologies & Frameworks |
| :--- | :--- |
| **Frontend UI** | **React 19**, **Vite 8**, **Tailwind CSS 4**, **Recharts 3**, **Lucide Icons**, **Vitest** |
| **Backend Core** | **Python 3.12**, **FastAPI 0.115**, **SQLAlchemy 2.0 ORM**, **Alembic**, **PyJWT (HS256)**, **SlowAPI**, **Pytest** |
| **AI Microservice** | **FastAPI**, **Scikit-Learn (RandomForestRegressor & IsolationForest)**, **NumPy**, **Pandas** |
| **Database & Cache** | **PostgreSQL 16-alpine**, SQLite (Development / Unit Test Fallback) |
| **DevOps & Security** | **Docker**, **Docker Compose**, **Nginx (SSL / HSTS / CORS Hardened)**, **Certbot** |

---

## 🔒 Production Security Hardening

- **HttpOnly Refresh Token Cookies:** Token rotation with reuse detection and automated session revocation upon theft attempt.
- **Container Network Isolation:** PostgreSQL (`5432`), Backend (`8000`), and AI Service (`8001`) ports are isolated from the host machine and accessible **ONLY** via Nginx internal Docker network.
- **DoS Protection & Rate Limiting:** Powered by `SlowAPI` (5 attempts / min on authentication endpoints with `HTTP 429` enforcement).
- **Automated PostgreSQL Backups:** Daily timestamped Gzip database backups with automatic 7-day retention cleanup policy.
- **Strict CORS & Headers:** Wildcard `*` disabled in production; HSTS (`max-age=31536000`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` enabled.

---

## 🚀 Quick Start with Docker Compose

### 1. Clone Repository & Setup Environment Variables
```bash
git clone https://github.com/dziyodullayev100/uzen-enermind-ai.git
cd uzen-enermind-ai
cp .env.example .env
```

### 2. Launch Local Stack (Development)
```bash
docker compose up -d --build
```
Access the application:
- **Frontend App:** [http://localhost:3000](http://localhost:3000)
- **Backend REST API:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **AI Microservice:** [http://localhost:8001/docs](http://localhost:8001/docs)

### 3. Launch Hardened Production Stack
```bash
docker compose -f docker-compose.prod.yml up -d --build
```

---

## 📊 Automated Test Suite & Quality Audit

The platform includes **234+ automated tests** covering unit, integration, microservices, load testing, and end-to-end multi-browser Playwright execution:

| Test Suite | Framework | Total Tests | Status | Verification Scope |
| :--- | :--- | :--- | :--- | :--- |
| **Backend Core** | Pytest | 75 | **PASSED (100%)** | Auth, Building CRUD, Device Toggle, Period Aggregation |
| **AI Microservice** | Pytest | 62 | **PASSED (100%)** | 24h Load Forecasting, HVAC Peak Shaving, Anomaly Detection |
| **Frontend UI** | Vitest | 64 | **PASSED (100%)** | Component Rendering, State Management, Tab Filters |
| **Database & Security** | Pytest | 25 | **PASSED (100%)** | CORS Filtering, Cookie Security, Rate Limiting, Backup Script |
| **System & E2E** | Playwright | 8 | **PASSED (100%)** | 2-Browser Context WebSocket Real-time Sync & Token Rotation |
| **Load Testing** | Locust | 8 | **PASSED (100%)** | 50 Parallel Workers (36.2 req/sec, 0.0% Error Rate) |

To run backend tests locally:
```bash
cd backend
python -m pytest -v
```

To run frontend tests locally:
```bash
cd frontend
npm run test
```

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
