"""
backend/tests/test_analytics_period.py — Automated Pytest Suite for Analytics Period Aggregation
=================================================================================================
Tests GET /api/readings/hourly for 4 period options:
  - 'Kunlik'   -> 8 time points
  - 'Haftalik' -> 7 day points
  - 'Oylik'    -> 4 week points
  - 'Yillik'   -> 12 month points
Verifies status 200, correct schema keys, non-null values, and expected data point counts.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestAnalyticsPeriodAggregation:
    """Pytest suite testing dynamic period filtering in /api/readings/hourly"""

    @pytest.mark.parametrize("period,expected_count,expected_first_time", [
        ("Kunlik", 8, "00:00"),
        ("Haftalik", 7, "Dush"),
        ("Oylik", 4, "1-Hafta"),
        ("Yillik", 12, "Yan"),
    ])
    def test_analytics_period_aggregation(self, period, expected_count, expected_first_time):
        response = client.get(f"/api/readings/hourly?period={period}")
        assert response.status_code == 200, f"Expected 200 for period '{period}', got {response.status_code}"
        
        data = response.json()
        assert "period" in data
        assert data["period"] == period
        assert "total_kwh" in data
        assert isinstance(data["total_kwh"], (int, float))
        assert data["total_kwh"] > 0
        
        assert "solar_share_pct" in data
        assert isinstance(data["solar_share_pct"], (int, float))
        
        assert "peak_kw" in data
        assert isinstance(data["peak_kw"], (int, float))
        assert data["peak_kw"] > 0
        
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == expected_count, f"Expected {expected_count} data points for period '{period}', got {len(data['data'])}"
        
        first_point = data["data"][0]
        assert "time" in first_point
        assert "grid" in first_point
        assert "solar" in first_point
        assert "forecast" in first_point
        assert first_point["time"] == expected_first_time, f"Expected first time point '{expected_first_time}', got '{first_point['time']}'"

    def test_default_period_is_kunlik(self):
        response = client.get("/api/readings/hourly")
        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "Kunlik"
        assert len(data["data"]) == 8
