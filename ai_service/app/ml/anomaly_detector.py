from typing import List
from app.schemas.prediction import HourlyReadingInput, AnomalyRecommendation, RecommendationResponse

class AnomalyDetector:
  def analyze(self, building_id: int, history: List[HourlyReadingInput]) -> RecommendationResponse:
    recommendations = []
    anomalies_count = 0

    if not history:
      # Return default smart recommendations if no historical data provided yet
      return RecommendationResponse(
        building_id=building_id,
        anomalies_detected=1,
        recommendations=[
          AnomalyRecommendation(
            id=1,
            title="HVAC haroratini 1°C ga oshirish",
            description="Pik soatlarda (14:00-17:00) havo sovutgich haroratini 23°C dan 24°C ga o'zgartirish orqali kuniga 18,500 so'm tejash mumkin.",
            potential_savings_uzs="18,500 so'm / kun",
            impact="Yuqori",
            type="hvac"
          ),
          AnomalyRecommendation(
            id=2,
            title="Quyosh batareyasidan pik paytida foydalanish",
            description="Soat 12:00 da batareyani to'liq zaryadlab, 18:00 dan keyin tarmoqdan foydalanishni 35% ga kamaytiring.",
            potential_savings_uzs="42,000 so'm / kun",
            impact="O'rta",
            type="solar"
          )
        ]
      )

    powers = [r.power_kw for r in history]
    avg_power = sum(powers) / len(powers) if powers else 0.0

    # Rule 1: High HVAC Peak Consumption Anomaly
    peak_readings = [r for r in history if r.power_kw > avg_power * 1.3]
    if peak_readings:
      anomalies_count += len(peak_readings)
      recommendations.append(
        AnomalyRecommendation(
          id=1,
          title="Pik soatlarda HVAC optimal harorati (24°C)",
          description=f"Binoda pik soatlarda quvvat {round(max(powers), 1)} kW ga yetmoqda. Termostatni 24°C ga o'tkazish tavsiya etiladi.",
          potential_savings_uzs=f"{int(avg_power * 800)} so'm / kun",
          impact="Yuqori",
          type="hvac"
        )
      )

    # Rule 2: Solar Energy Surplus Utilization
    solar_readings = [r for r in history if r.solar_kw and r.solar_kw > 10.0]
    if solar_readings:
      recommendations.append(
        AnomalyRecommendation(
          id=2,
          title="Quyosh energiyasini BESS batareyasiga to'plash",
          description="Tushki quyosh pik vaqtida (11:00-15:00) ortiqcha quyosh energiyasini BESS batareyasiga quvvatlash.",
          potential_savings_uzs="35,000 so'm / kun",
          impact="O'rta",
          type="battery"
        )
      )

    return RecommendationResponse(
      building_id=building_id,
      anomalies_detected=anomalies_count,
      recommendations=recommendations
    )

anomaly_detector = AnomalyDetector()
