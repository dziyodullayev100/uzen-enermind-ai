import React, { useState, useEffect } from 'react';
import MetricCard from '../components/MetricCard';
import AIRecommendationCard from '../components/AIRecommendationCard';
import Toggle from '../components/Toggle';
import { fetchDashboardData, fetchDevices, updateDeviceState, fetchAIRecommendations, isSystemLive } from '../services/api';
import { telemetryWS } from '../services/websocket';

export default function HomeOverview() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const live = isSystemLive();

  useEffect(() => {
    async function loadData() {
      const [dashData, deviceList, aiRecs] = await Promise.all([
        fetchDashboardData(),
        fetchDevices(),
        fetchAIRecommendations()
      ]);

      setData({
        ...dashData,
        devices: deviceList,
        aiRecommendations: aiRecs
      });
      setLoading(false);
    }
    loadData();

    // Connect to WebSocket stream and listen for real-time device state pushes
    telemetryWS.connect();
    const unsubscribe = telemetryWS.addListener((wsMessage) => {
      if (wsMessage && wsMessage.event_type === 'DEVICE_STATE_CHANGED') {
        setData(prev => {
          if (!prev || !prev.devices) return prev;
          return {
            ...prev,
            devices: prev.devices.map(d =>
              d.id === wsMessage.device_id ? { ...d, status: wsMessage.is_active } : d
            )
          };
        });
      }
    });

    return () => unsubscribe();
  }, []);

  const handleApplyRecommendation = (recId) => {
    setData(prev => ({
      ...prev,
      aiRecommendations: prev.aiRecommendations.map(r =>
        r.id === recId ? { ...r, applied: true } : r
      ),
      overview: {
        ...prev.overview,
        todayCostUzs: Math.max(0, prev.overview.todayCostUzs - 18500),
        efficiencyScore: Math.min(100, prev.overview.efficiencyScore + 3)
      }
    }));
  };

  const handleToggleDevice = async (deviceId) => {
    const device = data.devices.find(d => d.id === deviceId);
    if (!device) return;

    const newStatus = !device.status;

    // Optimistic UI update
    setData(prev => ({
      ...prev,
      devices: prev.devices.map(d =>
        d.id === deviceId ? { ...d, status: newStatus } : d
      )
    }));

    // Real API call to Backend PATCH /api/devices/{id}
    try {
      await updateDeviceState(deviceId, newStatus);
      // Refresh summary KPIs after device toggle
      const updatedSummary = await fetchDashboardData();
      if (updatedSummary) {
        setData(prev => ({ ...prev, overview: updatedSummary.overview }));
      }
    } catch (err) {
      console.error("Failed to toggle device.", err);
    }
  };

  if (loading || !data) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="w-10 h-10 border-4 border-primary-container border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  // Calculate dynamic savings percentage based on efficiency score
  const savingsPct = Math.round((data.overview.efficiencyScore / 100) * 30);

  return (
    <div className="max-w-7xl mx-auto space-y-6 pb-20 md:pb-8">
      {/* Offline Demo Warning Banner */}
      {!live && (
        <div className="bg-amber-50 border border-amber-200 text-amber-900 px-4 py-2.5 rounded-xl text-xs flex items-center justify-between shadow-xs">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-amber-600 text-lg">info</span>
            <span>
              <strong>Offline / Demo Rejim:</strong> Backend API aloqasi mavjud bo'lmagani sababli ma'lumotlar mock-fallback ko'rinishida ko'rsatilmoqda.
            </span>
          </div>
          <span className="font-bold bg-amber-200 text-amber-900 px-2 py-0.5 rounded-md text-[10px]">
            DEMO MODE
          </span>
        </div>
      )}

      {/* Header Notification & User Bar */}
      <header className="flex justify-between items-center py-2 border-b border-outline-variant/20">
        <div>
          <h2 className="text-xl md:text-2xl font-bold text-on-surface">Xush kelibsiz! 👋</h2>
          <p className="text-xs text-on-surface-variant">Bugun binongiz energiya va AI optimizatsiya holati</p>
        </div>

        <div className="flex items-center gap-3">
          <button className="relative p-2 rounded-full hover:bg-surface-container-high transition-colors">
            <span className="material-symbols-outlined text-on-surface-variant">notifications</span>
            <span className="absolute top-1 right-1 w-2.5 h-2.5 bg-red-500 rounded-full border-2 border-white" />
          </button>

          <div className="flex items-center gap-2 pl-2 border-l border-outline-variant/30">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-orange-400 to-amber-500 flex items-center justify-center text-white font-bold text-xs">
              UZ
            </div>
            <span className="hidden sm:inline text-xs font-semibold text-on-surface">Administrator</span>
          </div>
        </div>
      </header>

      {/* Hero Savings Card (Dynamic DB-driven values) */}
      <section
        className="rounded-2xl p-6 relative overflow-hidden shadow-md text-white"
        style={{
          background: 'linear-gradient(135deg, #FF7A2F 0%, #FFA366 100%)',
          backgroundImage: `linear-gradient(135deg, #FF7A2F 0%, #FFA366 100%), url("data:image/svg+xml,%3Csvg viewBox='0 0 1440 320' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath fill='%23ffffff' fill-opacity='0.2' d='M0,192L48,202.7C96,213,192,235,288,218.7C384,203,480,149,576,144C672,139,768,181,864,202.7C960,224,1056,224,1152,197.3C1248,171,1344,117,1392,90.7L1440,64L1440,320L1392,320C1344,320,1248,320,1152,320C1056,320,960,320,864,320C768,320,672,320,576,320C480,320,384,320,288,320C192,320,96,320,48,320L0,320Z'%3E%3C/path%3E%3C/svg%3E")`,
          backgroundPosition: 'bottom',
          backgroundSize: 'cover',
          backgroundRepeat: 'no-repeat'
        }}
      >
        <div className="relative z-10 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/20 backdrop-blur-md text-xs font-medium mb-3">
              <span>🍃 AI Energiya Tejamkorligi</span>
            </div>
            <div className="flex items-baseline gap-3 mb-1">
              <span className="text-4xl sm:text-5xl font-extrabold tracking-tight">{savingsPct}% Tejash</span>
              <span className="text-sm font-semibold opacity-90">({data.overview.efficiencyScore}% Samaradorlik)</span>
            </div>
            <p className="text-xs text-white/80">
              Bugungi umumiy hisoblangan xarajat: {data.overview.todayCostUzs.toLocaleString()} so'm
            </p>
          </div>

          <div className="w-16 h-16 bg-white/20 rounded-2xl flex items-center justify-center backdrop-blur-md shrink-0 shadow-inner">
            <span className="material-symbols-outlined text-4xl text-white">bolt</span>
          </div>
        </div>
      </section>

      {/* Primary KPI Grid */}
      <section>
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-base font-semibold text-on-surface">Asosiy Ko'rsatkichlar</h3>
          <span className="text-xs font-medium text-primary cursor-pointer hover:underline">Barchasi →</span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <MetricCard
            title="Joriy Yuklama"
            value={data.overview.currentLoadKw}
            unit="kW"
            subtitle="Pik yuklama 50kW"
            icon="bolt"
            badge="-12% kechagidan"
            badgeType="positive"
          />
          <MetricCard
            title="Bugungi Xarajat"
            value={data.overview.todayCostUzs.toLocaleString()}
            unit="so'm"
            subtitle="Tarif 900 so'm/kWh"
            icon="payments"
            iconBg="rgba(0, 174, 221, 0.1)"
            badge="Standard"
            badgeType="warning"
          />
          <MetricCard
            title="Quyosh Gen"
            value={data.overview.solarPowerKw}
            unit="kW"
            subtitle="Generatsiya 43%"
            icon="solar_power"
            iconBg="rgba(255, 163, 102, 0.15)"
            badge="+18% quyoshli"
            badgeType="positive"
          />
          <MetricCard
            title="BESS Batareya"
            value={`${data.overview.batteryPercent}%`}
            unit=""
            subtitle="Auto Discharge Rejimi"
            icon="battery_charging_full"
            iconBg="rgba(16, 185, 129, 0.1)"
            badge="Zaxira Tayyor"
            badgeType="positive"
          />
        </div>
      </section>

      {/* AI Smart Recommendations Section */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary-container">auto_awesome</span>
          <h3 className="text-base font-semibold text-on-surface">AI Smart Tavsiyalar</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.aiRecommendations.map(rec => (
            <AIRecommendationCard
              key={rec.id}
              recommendation={rec}
              onApply={handleApplyRecommendation}
            />
          ))}
        </div>
      </section>

      {/* Live Systems Control List */}
      <section className="bg-surface-container-lowest rounded-xl p-4 border border-outline-variant/20 shadow-sm space-y-4">
        <div className="flex justify-between items-center">
          <h3 className="text-base font-semibold text-on-surface">Tizimlar Holati & Tezkor Boshqaruv</h3>
          <span className="text-xs text-on-surface-variant">{data.devices.filter(d => d.status).length} / {data.devices.length} Faol</span>
        </div>

        <div className="divide-y divide-outline-variant/15">
          {data.devices.map(device => (
            <div key={device.id} className="py-3 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${
                  device.status ? 'bg-primary-container/15 text-primary-container' : 'bg-gray-200 text-gray-500'
                }`}>
                  <span className="material-symbols-outlined text-xl">
                    {device.category === 'HVAC' ? 'ac_unit' :
                     device.category === 'Yoritish' ? 'lightbulb' :
                     device.category === 'Quyosh' ? 'solar_power' : 'battery_charging_full'}
                  </span>
                </div>
                <div>
                  <h4 className="text-sm font-semibold text-on-surface">{device.name}</h4>
                  <p className="text-xs text-on-surface-variant">
                    {device.category} • {device.powerKw} kW • {device.status ? '● Yoqilgan' : '○ O\'chirilgan'}
                  </p>
                </div>
              </div>

              <Toggle
                enabled={device.status}
                onChange={() => handleToggleDevice(device.id)}
              />
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
