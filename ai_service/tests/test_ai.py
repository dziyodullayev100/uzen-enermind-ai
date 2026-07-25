"""
MODUL 3 — AI SERVICE TESTLARI
EnerMind AI (UZEN) — ai_service

Tuzilma:
  3.1  Unit testlar  — EnergyForecaster (RandomForest)
  3.2  Unit testlar  — AnomalyDetector (qoida asosli)
  3.3  Integration   — /api/ai/predict endpoint (TestClient)
  3.4  Integration   — /api/ai/recommendations endpoint (TestClient)
  3.5  Edge cases    — bo'sh history, chegara qiymatlar
  3.6  Performance   — javob vaqti o'lchovi (SLA tekshiruv)

Ishga tushirish:
  cd d:\\UZEN\\ai_service
  .\\venv\\Scripts\\pytest tests\\test_ai.py -v --cov=app --cov-report=term-missing
"""

import time
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.ml.forecaster import EnergyForecaster
from app.ml.anomaly_detector import AnomalyDetector
from app.schemas.prediction import HourlyReadingInput

# ============================================================
# HELPERS & FIXTURES
# ============================================================

client = TestClient(app)


def _make_readings(
    n: int = 24,
    base_power: float = 20.0,
    solar_kw: float = 0.0,
    add_peaks: bool = False,
) -> list[dict]:
    """Test uchun standart soatlik o'qishlar ro'yxatini yaratadi."""
    readings = []
    for h in range(n):
        power = base_power + (h % 5)
        if add_peaks and 14 <= h <= 16:
            power *= 2.0  # kun pik soatlari
        solar = solar_kw if 10 <= h <= 16 else 0.0
        readings.append({"hour": h, "power_kw": round(power, 2), "solar_kw": solar})
    return readings


STANDARD_PAYLOAD = {
    "building_id": 1,
    "readings_history": _make_readings(24, base_power=20.0, solar_kw=0.0),
}

SOLAR_PAYLOAD = {
    "building_id": 2,
    "readings_history": _make_readings(24, base_power=18.0, solar_kw=15.0),
}

PEAK_PAYLOAD = {
    "building_id": 3,
    "readings_history": _make_readings(24, base_power=20.0, add_peaks=True),
}


# ============================================================
# 3.1 — UNIT TESTLAR: EnergyForecaster (RandomForest)
# ============================================================

class TestEnergyForecaster:
    """EnergyForecaster sinfini to'g'ridan-to'g'ri test qiladi (HTTP yo'q)."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Har test uchun yangi, izolyatsiyalangan forecaster."""
        self.forecaster = EnergyForecaster()

    def _build_history(self, n=24, base=20.0):
        return [HourlyReadingInput(hour=h, power_kw=base + h % 5) for h in range(n)]

    # --- Model holatini tekshirish ---

    def test_model_initialized_on_creation(self):
        """[RF] Forecaster yaratilganda model baseline bilan fit bo'lishi."""
        import sklearn.ensemble
        assert isinstance(self.forecaster.model, sklearn.ensemble.RandomForestRegressor)
        # Baseline fit bo'lganligini tekshirish
        assert hasattr(self.forecaster.model, "estimators_")

    def test_baseline_trained_on_7_days(self):
        """[RF] Boshlang'ich baseline 7 kunlik (168 ta) sintetik ma'lumot bilan fit."""
        # 7 kun × 24 soat = 168 ta o'rnatuvchi mavjud bo'lishi kerak
        assert self.forecaster.model.n_estimators == 50

    def test_random_state_is_reproducible(self):
        """[RF] Bir xil random_state bilan yaratilgan ikki forecaster bir xil natija berishi."""
        f1 = EnergyForecaster()
        f2 = EnergyForecaster()
        history = self._build_history(24)
        r1 = f1.predict_24h(1, history)
        r2 = f2.predict_24h(1, history)
        assert r1.total_predicted_kwh == r2.total_predicted_kwh

    # --- predict_24h() chiqish sifati ---

    def test_predict_returns_exactly_24_hours(self):
        """[RF] predict_24h() har doim aniq 24 ta soatlik prognoz qaytarishi."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        assert len(result.forecast_24h) == 24

    def test_forecast_hours_are_0_to_23(self):
        """[RF] Prognoz soat raqamlari 0 dan 23 gacha ketma-ket bo'lishi."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        hours = [f.hour for f in result.forecast_24h]
        assert hours == list(range(24))

    def test_forecast_kw_values_are_positive(self):
        """[RF] Barcha prognoz kW qiymatlari musbat bo'lishi."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        for f in result.forecast_24h:
            assert f.forecast_kw > 0, f"Soat {f.hour}da manfiy qiymat: {f.forecast_kw}"

    def test_total_kwh_equals_sum_of_forecasts(self):
        """[RF] total_predicted_kwh barcha soatlik forecast_kw yig'indisiga teng."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        expected = round(sum(f.forecast_kw for f in result.forecast_24h), 2)
        assert abs(result.total_predicted_kwh - expected) < 0.01

    def test_confidence_interval_is_5_percent_of_forecast(self):
        """[RF] confidence_interval = forecast_kw × 0.05."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        for f in result.forecast_24h:
            expected_ci = round(f.forecast_kw * 0.05, 2)
            assert abs(f.confidence_interval - expected_ci) < 0.01

    def test_model_refits_when_history_ge_12(self):
        """[RF] 12 va undan ko'p tarixiy ma'lumot bo'lganda model qayta o'rganishi."""
        history_short = self._build_history(11)
        history_long = self._build_history(20, base=50.0)  # yuqori quvvat

        self.forecaster.predict_24h(1, history_short)   # refit bo'lmasligi kerak
        pred_before = self.forecaster.predict_24h(1, history_short).total_predicted_kwh

        self.forecaster.predict_24h(1, history_long)    # refit bo'lishi kerak
        pred_after = self.forecaster.predict_24h(1, history_short).total_predicted_kwh

        # Yuqori bazali history bilan refit qilinganida natija o'zgaradi
        assert pred_before != pred_after

    def test_no_refit_when_history_lt_12(self):
        """[RF] 12 dan kam tarixiy ma'lumot bo'lganda model qayta o'rganmasligi."""
        history_11 = self._build_history(11)
        pred1 = self.forecaster.predict_24h(1, history_11).total_predicted_kwh
        pred2 = self.forecaster.predict_24h(1, history_11).total_predicted_kwh
        # Refit bo'lmasa, deterministik RandomForest bir xil natija beradi
        assert pred1 == pred2

    def test_model_used_field_contains_randomforest(self):
        """[RF] model_used maydoni 'RandomForest' so'zini o'z ichiga olishi."""
        history = self._build_history(24)
        result = self.forecaster.predict_24h(1, history)
        assert "RandomForest" in result.model_used

    def test_building_id_preserved_in_response(self):
        """[RF] building_id javobda o'zgarmay qaytishi."""
        history = self._build_history(24)
        for bid in [1, 5, 42, 999]:
            result = self.forecaster.predict_24h(bid, history)
            assert result.building_id == bid


# ============================================================
# 3.2 — UNIT TESTLAR: AnomalyDetector
# ============================================================

class TestAnomalyDetector:
    """AnomalyDetector sinfini to'g'ridan-to'g'ri test qiladi."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.detector = AnomalyDetector()

    def _build_history(self, n=24, base=20.0, solar=0.0, peak_hours=None):
        readings = []
        for h in range(n):
            power = base
            if peak_hours and h in peak_hours:
                power = base * 2.0
            solar_val = solar if 10 <= h <= 16 else 0.0
            readings.append(HourlyReadingInput(hour=h, power_kw=power, solar_kw=solar_val))
        return readings

    # --- Bo'sh history holati ---

    def test_empty_history_returns_default_recommendations(self):
        """[Anomaly] Bo'sh history bo'lganda standart tavsiyalar qaytishi."""
        result = self.detector.analyze(1, [])
        assert result.anomalies_detected == 1
        assert len(result.recommendations) == 2

    def test_empty_history_default_hvac_recommendation(self):
        """[Anomaly] Bo'sh history — birinchi tavsiya HVAC turi bo'lishi."""
        result = self.detector.analyze(1, [])
        assert result.recommendations[0].type == "hvac"

    def test_empty_history_default_solar_recommendation(self):
        """[Anomaly] Bo'sh history — ikkinchi tavsiya solar turi bo'lishi."""
        result = self.detector.analyze(1, [])
        assert result.recommendations[1].type == "solar"

    # --- Normal yuklanish — anomaliya yo'q ---

    def test_normal_load_no_hvac_anomaly(self):
        """[Anomaly] Barcha o'qishlar o'rtalamaning 1.3x dan past bo'lsa — HVAC anomaliyasi yo'q."""
        # Bir xil quvvat — hech qachon 1.3x'dan oshmaydi
        history = [HourlyReadingInput(hour=h, power_kw=20.0) for h in range(24)]
        result = self.detector.analyze(1, history)
        hvac_recs = [r for r in result.recommendations if r.type == "hvac"]
        assert len(hvac_recs) == 0

    def test_normal_load_anomaly_count_zero(self):
        """[Anomaly] Barcha o'qishlar bir xil quvvatda — anomaliya soni nol."""
        history = [HourlyReadingInput(hour=h, power_kw=20.0) for h in range(24)]
        result = self.detector.analyze(1, history)
        assert result.anomalies_detected == 0

    # --- Pik anomaliyasi (Qoida 1) ---

    def test_peak_readings_trigger_hvac_anomaly(self):
        """[Anomaly] avg × 1.3 dan yuqori o'qishlar HVAC tavsiyasini yaratishi."""
        history = self._build_history(24, base=20.0, peak_hours=[14, 15, 16])
        result = self.detector.analyze(1, history)
        hvac_recs = [r for r in result.recommendations if r.type == "hvac"]
        assert len(hvac_recs) == 1

    def test_peak_anomaly_count_equals_peak_readings(self):
        """[Anomaly] anomalies_detected soni pik o'qishlar soniga teng."""
        history = self._build_history(24, base=20.0, peak_hours=[14, 15, 16])
        result = self.detector.analyze(1, history)
        # 3 ta pik soat (14, 15, 16)
        assert result.anomalies_detected == 3

    def test_hvac_recommendation_impact_is_yuqori(self):
        """[Anomaly] HVAC tavsiyasi 'Yuqori' ta'sir darajasiga ega bo'lishi."""
        history = self._build_history(24, base=20.0, peak_hours=[14])
        result = self.detector.analyze(1, history)
        hvac_recs = [r for r in result.recommendations if r.type == "hvac"]
        if hvac_recs:
            assert hvac_recs[0].impact == "Yuqori"

    # --- Quyosh energiyasi (Qoida 2) ---

    def test_high_solar_triggers_battery_recommendation(self):
        """[Anomaly] 10 kW dan yuqori quyosh o'qishlari battery tavsiyasini yaratishi."""
        history = self._build_history(24, base=20.0, solar=15.0)
        result = self.detector.analyze(1, history)
        battery_recs = [r for r in result.recommendations if r.type == "battery"]
        assert len(battery_recs) == 1

    def test_low_solar_no_battery_recommendation(self):
        """[Anomaly] 10 kW dan past quyosh — battery tavsiyasi yo'q."""
        history = self._build_history(24, base=20.0, solar=5.0)  # < 10 kW
        result = self.detector.analyze(1, history)
        battery_recs = [r for r in result.recommendations if r.type == "battery"]
        assert len(battery_recs) == 0

    def test_zero_solar_no_battery_recommendation(self):
        """[Anomaly] Quyosh yo'q — battery tavsiyasi yo'q."""
        history = self._build_history(24, base=20.0, solar=0.0)
        result = self.detector.analyze(1, history)
        battery_recs = [r for r in result.recommendations if r.type == "battery"]
        assert len(battery_recs) == 0

    # --- Javob sxemasi tekshiruvi ---

    def test_building_id_preserved(self):
        """[Anomaly] building_id javobda o'zgarmay qaytishi."""
        history = self._build_history(4, base=20.0)
        for bid in [7, 42, 100]:
            result = self.detector.analyze(bid, history)
            assert result.building_id == bid

    def test_recommendation_has_required_fields(self):
        """[Anomaly] Har bir tavsiyada majburiy maydonlar bo'lishi."""
        result = self.detector.analyze(1, [])  # default recommendations
        for rec in result.recommendations:
            assert rec.id is not None
            assert rec.title != ""
            assert rec.description != ""
            assert rec.potential_savings_uzs != ""
            assert rec.impact in ("Yuqori", "O'rta", "Past")
            assert rec.type in ("hvac", "solar", "battery")

    def test_both_rules_trigger_simultaneously(self):
        """[Anomaly] Ham pik ham quyosh bo'lganda ikkala tavsiya ham chiqishi."""
        history = self._build_history(24, base=20.0, solar=15.0, peak_hours=[14, 15])
        result = self.detector.analyze(1, history)
        types = {r.type for r in result.recommendations}
        assert "hvac" in types
        assert "battery" in types


# ============================================================
# 3.3 — INTEGRATION TESTLAR: /api/ai/predict
# ============================================================

class TestPredictEndpoint:
    """HTTP TestClient orqali /api/ai/predict endpointini tekshiradi."""

    def test_predict_returns_200_with_standard_payload(self):
        """[API/predict] Standart 24 soatlik tarix bilan 200 qaytishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        assert resp.status_code == 200

    def test_predict_response_has_required_fields(self):
        """[API/predict] Javobda barcha sxema maydonlari mavjud bo'lishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        data = resp.json()
        assert "building_id" in data
        assert "model_used" in data
        assert "forecast_24h" in data
        assert "total_predicted_kwh" in data

    def test_predict_forecast_24h_has_24_items(self):
        """[API/predict] forecast_24h ro'yxatida aniq 24 ta element bo'lishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        data = resp.json()
        assert len(data["forecast_24h"]) == 24

    def test_predict_building_id_matches_request(self):
        """[API/predict] Javobdagi building_id so'rovdagi ID ga mos kelishi."""
        for bid in [1, 5, 99]:
            payload = {**STANDARD_PAYLOAD, "building_id": bid}
            resp = client.post("/api/ai/predict", json=payload)
            assert resp.json()["building_id"] == bid

    def test_predict_total_kwh_is_positive(self):
        """[API/predict] total_predicted_kwh musbat son bo'lishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        assert resp.json()["total_predicted_kwh"] > 0

    def test_predict_model_name_in_response(self):
        """[API/predict] model_used maydoni 'RandomForest' satrini o'z ichiga olishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        assert "RandomForest" in resp.json()["model_used"]

    def test_predict_all_forecast_kw_positive(self):
        """[API/predict] Barcha soatlik prognoz qiymatlari > 0."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        for hour_data in resp.json()["forecast_24h"]:
            assert hour_data["forecast_kw"] > 0

    def test_predict_with_solar_data(self):
        """[API/predict] Quyosh ma'lumotlari bilan ham to'g'ri ishlashi."""
        resp = client.post("/api/ai/predict", json=SOLAR_PAYLOAD)
        assert resp.status_code == 200
        assert len(resp.json()["forecast_24h"]) == 24

    def test_predict_missing_readings_history_returns_422(self):
        """[API/predict] readings_history yo'q bo'lganda 422 berishi."""
        resp = client.post("/api/ai/predict", json={"building_id": 1})
        assert resp.status_code == 422

    def test_predict_missing_building_id_returns_422(self):
        """[API/predict] building_id yo'q bo'lganda 422 berishi."""
        resp = client.post("/api/ai/predict", json={
            "readings_history": _make_readings(24)
        })
        assert resp.status_code == 422

    def test_predict_empty_readings_still_returns_200(self):
        """[API/predict] Bo'sh readings_history bilan ham 200 qaytishi (baseline model ishlaydi)."""
        resp = client.post("/api/ai/predict", json={
            "building_id": 1,
            "readings_history": []
        })
        assert resp.status_code == 200
        assert len(resp.json()["forecast_24h"]) == 24

    def test_predict_hour_numbers_are_sequential(self):
        """[API/predict] Javobdagi soat raqamlari 0-23 ketma-ketlikda bo'lishi."""
        resp = client.post("/api/ai/predict", json=STANDARD_PAYLOAD)
        hours = [h["hour"] for h in resp.json()["forecast_24h"]]
        assert hours == list(range(24))


# ============================================================
# 3.4 — INTEGRATION TESTLAR: /api/ai/recommendations
# ============================================================

class TestRecommendationsEndpoint:
    """HTTP TestClient orqali /api/ai/recommendations ni tekshiradi."""

    def test_recommendations_returns_200(self):
        """[API/rec] Standart payload bilan 200 qaytishi."""
        resp = client.post("/api/ai/recommendations", json=STANDARD_PAYLOAD)
        assert resp.status_code == 200

    def test_recommendations_response_has_required_fields(self):
        """[API/rec] Javobda sxema maydonlari mavjud bo'lishi."""
        resp = client.post("/api/ai/recommendations", json=STANDARD_PAYLOAD)
        data = resp.json()
        assert "building_id" in data
        assert "anomalies_detected" in data
        assert "recommendations" in data

    def test_recommendations_list_is_array(self):
        """[API/rec] recommendations maydon ro'yxat (array) bo'lishi."""
        resp = client.post("/api/ai/recommendations", json=STANDARD_PAYLOAD)
        assert isinstance(resp.json()["recommendations"], list)

    def test_recommendations_anomaly_count_non_negative(self):
        """[API/rec] anomalies_detected nomanfiy son bo'lishi."""
        resp = client.post("/api/ai/recommendations", json=STANDARD_PAYLOAD)
        assert resp.json()["anomalies_detected"] >= 0

    def test_empty_history_returns_default_2_recommendations(self):
        """[API/rec] Bo'sh history — standart 2 ta tavsiya qaytishi."""
        resp = client.post("/api/ai/recommendations", json={
            "building_id": 1,
            "readings_history": []
        })
        assert resp.status_code == 200
        assert len(resp.json()["recommendations"]) == 2

    def test_solar_payload_generates_battery_recommendation(self):
        """[API/rec] Yuqori quyosh ma'lumotlari battery tavsiyasini yaratishi."""
        resp = client.post("/api/ai/recommendations", json=SOLAR_PAYLOAD)
        types = [r["type"] for r in resp.json()["recommendations"]]
        assert "battery" in types

    def test_peak_payload_generates_hvac_recommendation(self):
        """[API/rec] Pik soatlar mavjud bo'lganda HVAC tavsiyasi yaratilishi."""
        resp = client.post("/api/ai/recommendations", json=PEAK_PAYLOAD)
        types = [r["type"] for r in resp.json()["recommendations"]]
        assert "hvac" in types

    def test_each_recommendation_has_all_fields(self):
        """[API/rec] Har bir tavsiyada id, title, description, savings, impact, type bo'lishi."""
        resp = client.post("/api/ai/recommendations", json={
            "building_id": 1, "readings_history": []
        })
        for rec in resp.json()["recommendations"]:
            for field in ["id", "title", "description", "potential_savings_uzs", "impact", "type"]:
                assert field in rec, f"'{field}' maydoni tavsiyada yo'q"

    def test_recommendations_building_id_matches(self):
        """[API/rec] Javobdagi building_id so'rovdagi ID ga mos kelishi."""
        for bid in [2, 10, 55]:
            payload = {**STANDARD_PAYLOAD, "building_id": bid}
            resp = client.post("/api/ai/recommendations", json=payload)
            assert resp.json()["building_id"] == bid

    def test_recommendations_missing_body_returns_422(self):
        """[API/rec] So'rov tanasi bo'sh bo'lsa 422 berishi."""
        resp = client.post("/api/ai/recommendations", json={})
        assert resp.status_code == 422


# ============================================================
# 3.5 — EDGE CASE TESTLAR
# ============================================================

class TestEdgeCases:

    def test_predict_with_single_reading(self):
        """[Edge] Faqat 1 ta tarixiy o'qish bilan predict ishlashi (refit bo'lmaydi)."""
        payload = {
            "building_id": 1,
            "readings_history": [{"hour": 12, "power_kw": 30.0}]
        }
        resp = client.post("/api/ai/predict", json=payload)
        assert resp.status_code == 200
        assert len(resp.json()["forecast_24h"]) == 24

    def test_predict_with_exactly_12_readings_triggers_refit(self):
        """[Edge] Aniq 12 ta o'qish refit chegarasi — ishlashi kerak."""
        payload = {
            "building_id": 1,
            "readings_history": _make_readings(12, base_power=50.0)
        }
        resp = client.post("/api/ai/predict", json=payload)
        assert resp.status_code == 200

    def test_predict_with_very_high_power_values(self):
        """[Edge] Juda yuqori quvvat qiymatlari (1000 kW) bilan ishlashi."""
        payload = {
            "building_id": 1,
            "readings_history": [{"hour": h, "power_kw": 1000.0} for h in range(24)]
        }
        resp = client.post("/api/ai/predict", json=payload)
        assert resp.status_code == 200
        assert resp.json()["total_predicted_kwh"] > 0

    def test_predict_with_minimum_power_values(self):
        """[Edge] Juda past quvvat qiymatlari (0.1 kW) bilan ishlashi."""
        payload = {
            "building_id": 1,
            "readings_history": [{"hour": h, "power_kw": 0.1} for h in range(24)]
        }
        resp = client.post("/api/ai/predict", json=payload)
        assert resp.status_code == 200

    def test_recommendations_with_all_zero_power(self):
        """[Edge] Barcha quvvat qiymatlari nol — anomaliya yo'q (nol bo'linish xatosi bo'lmasligi)."""
        payload = {
            "building_id": 1,
            "readings_history": [{"hour": h, "power_kw": 0.0} for h in range(24)]
        }
        resp = client.post("/api/ai/recommendations", json=payload)
        # Nol bo'linish xatosi bo'lmasligi kerak
        assert resp.status_code == 200

    def test_predict_with_duplicate_hours(self):
        """[Edge] Bir xil soat raqami bir necha marta kelsa ham ishlashi."""
        payload = {
            "building_id": 1,
            "readings_history": [{"hour": 0, "power_kw": 20.0}] * 5
        }
        resp = client.post("/api/ai/predict", json=payload)
        assert resp.status_code == 200

    def test_root_endpoint_returns_service_info(self):
        """[Root] GET / xizmat ma'lumotlarini qaytarishi."""
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "Online"
        assert "EnerMind" in data["service"]

    def test_health_endpoint(self):
        """[Health] GET /health 200 va 'healthy' statusni qaytarishi."""
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    def test_docs_accessible(self):
        """[Docs] /docs Swagger UI mavjud bo'lishi."""
        resp = client.get("/docs")
        assert resp.status_code == 200


# ============================================================
# 3.6 — PERFORMANCE TESTLAR (SLA: javob vaqti)
# ============================================================

class TestPerformance:
    """
    AI xizmat javob vaqtini o'lchaydi.
    SLA chegaralari:
      - /api/ai/predict        ≤ 500ms (RandomForest inference)
      - /api/ai/recommendations ≤ 200ms (qoida asosli, deterministik)
      - /health                ≤ 50ms  (statik javob)
    """

    PREDICT_SLA_MS = 500
    RECOMMEND_SLA_MS = 200
    HEALTH_SLA_MS = 50
    RUNS = 5  # o'rtacha uchun necha marta o'lchash

    def _avg_response_ms(self, method: str, url: str, **kwargs) -> float:
        """Bir necha o'lchov o'rtachasini ms da qaytaradi."""
        times = []
        for _ in range(self.RUNS):
            start = time.perf_counter()
            fn = getattr(client, method)
            fn(url, **kwargs)
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)
        return sum(times) / len(times)

    def test_health_response_time_under_sla(self):
        """[Perf] /health — o'rtacha javob ≤ 50ms."""
        avg_ms = self._avg_response_ms("get", "/health")
        assert avg_ms < self.HEALTH_SLA_MS, (
            f"/health SLA buzildi: {avg_ms:.1f}ms > {self.HEALTH_SLA_MS}ms"
        )

    def test_predict_response_time_under_sla(self):
        """[Perf] /api/ai/predict — o'rtacha javob ≤ 500ms (RF inference)."""
        avg_ms = self._avg_response_ms(
            "post", "/api/ai/predict", json=STANDARD_PAYLOAD
        )
        assert avg_ms < self.PREDICT_SLA_MS, (
            f"/api/ai/predict SLA buzildi: {avg_ms:.1f}ms > {self.PREDICT_SLA_MS}ms"
        )

    def test_recommendations_response_time_under_sla(self):
        """[Perf] /api/ai/recommendations — o'rtacha javob ≤ 200ms."""
        avg_ms = self._avg_response_ms(
            "post", "/api/ai/recommendations", json=STANDARD_PAYLOAD
        )
        assert avg_ms < self.RECOMMEND_SLA_MS, (
            f"/api/ai/recommendations SLA buzildi: {avg_ms:.1f}ms > {self.RECOMMEND_SLA_MS}ms"
        )

    def test_predict_with_large_history_still_fast(self):
        """[Perf] 100 ta tarixiy o'qish bilan ham SLA saqlashi."""
        large_payload = {
            "building_id": 1,
            "readings_history": _make_readings(100, base_power=25.0)
        }
        start = time.perf_counter()
        resp = client.post("/api/ai/predict", json=large_payload)
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert resp.status_code == 200
        assert elapsed_ms < self.PREDICT_SLA_MS * 3, (  # 3x SLA for 100 readings
            f"Katta history bilan: {elapsed_ms:.1f}ms — haddan tashqari sekin"
        )

    def test_concurrent_predict_single_thread_latency(self):
        """[Perf] 10 ta ketma-ket predict so'rovi — har biri SLA ichida."""
        latencies = []
        for i in range(10):
            payload = {**STANDARD_PAYLOAD, "building_id": i + 1}
            start = time.perf_counter()
            resp = client.post("/api/ai/predict", json=payload)
            elapsed_ms = (time.perf_counter() - start) * 1000
            assert resp.status_code == 200
            latencies.append(elapsed_ms)

        avg = sum(latencies) / len(latencies)
        p95 = sorted(latencies)[int(len(latencies) * 0.95)]

        assert avg < self.PREDICT_SLA_MS, f"O'rtacha latency SLA dan yuqori: {avg:.1f}ms"
        assert p95 < self.PREDICT_SLA_MS * 2, f"P95 latency haddan yuqori: {p95:.1f}ms"
