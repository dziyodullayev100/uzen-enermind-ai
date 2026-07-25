import React, { useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts';
import MetricCard from '../components/MetricCard';
import { fetchHourlyAnalytics, fetchCategoryBreakdown } from '../services/api';

export default function Analytics() {
  const [period, setPeriod] = useState('Kunlik');
  const [loading, setLoading] = useState(true);
  const [hourlyTrend, setHourlyTrend] = useState({
    total_kwh: 1245,
    solar_share_pct: 43.5,
    peak_kw: 38.2,
    data: []
  });
  const [categories, setCategories] = useState([]);

  // Fetch real analytics data from Backend DB whenever period tab changes
  useEffect(() => {
    async function loadAnalytics() {
      setLoading(true);
      try {
        const [trendData, catData] = await Promise.all([
          fetchHourlyAnalytics(period),
          fetchCategoryBreakdown()
        ]);

        if (trendData) {
          setHourlyTrend(trendData);
        }
        if (catData) {
          setCategories(catData);
        }
      } catch (err) {
        console.warn("Could not load real analytics data.");
      } finally {
        setLoading(false);
      }
    }

    loadAnalytics();
  }, [period]);

  return (
    <div className="max-w-7xl mx-auto space-y-6 pb-20 md:pb-8">
      {/* Header & Filter Tabs */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-xl md:text-2xl font-bold text-on-surface">Energiya Tahlillari 📊</h2>
          <p className="text-xs text-on-surface-variant">Quyosh generatsiyasi va tarmoq sarfining chuqur statistikasi (Real Backend DB)</p>
        </div>

        <div className="flex bg-surface-container p-1 rounded-xl gap-1">
          {['Kunlik', 'Haftalik', 'Oylik', 'Yillik'].map(tab => (
            <button
              key={tab}
              onClick={() => setPeriod(tab)}
              className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                period === tab
                  ? 'bg-primary-container text-white shadow-xs'
                  : 'text-on-surface-variant hover:text-on-surface'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* KPI Overview Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <MetricCard
          title="Jami Sarf (kWh)"
          value={hourlyTrend.total_kwh ? hourlyTrend.total_kwh.toLocaleString() : "1,245"}
          unit="kWh"
          subtitle={`${period} jami oqim`}
          icon="bolt"
          badge="-8% normadan"
          badgeType="positive"
        />
        <MetricCard
          title="Quyosh Ulushi"
          value={`${hourlyTrend.solar_share_pct || 43.5}%`}
          unit=""
          subtitle="Quyosh energiyasidan"
          icon="solar_power"
          iconBg="rgba(255, 163, 102, 0.15)"
          badge="Max Unum"
          badgeType="positive"
        />
        <MetricCard
          title="Pik Vaqt Sarfi"
          value={hourlyTrend.peak_kw || 38.2}
          unit="kW"
          subtitle="Pik soat holati"
          icon="show_chart"
          iconBg="rgba(239, 68, 68, 0.1)"
          badge="Pik Yuklama"
          badgeType="warning"
        />
        <MetricCard
          title="CO2 Qisqarishi"
          value="320"
          unit="kg"
          subtitle="Ekologik samara"
          icon="eco"
          iconBg="rgba(16, 185, 129, 0.1)"
          badge="Yashil Bino"
          badgeType="positive"
        />
      </div>

      {/* Main Consumption Dynamic Chart */}
      <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
          <div>
            <h3 className="text-base font-semibold text-on-surface flex items-center gap-2">
              <span className="text-primary-container">⚡</span> Elektr Sarfi & AI Prognoz Dinamikasi ({period})
            </h3>
            <p className="text-xs text-on-surface-variant">Tarmoqdan olingan kWh, Quyosh panel kWh va AI bashorati (DB Trend)</p>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#FF7A2F]" /> Tarmoq
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#00AEDD]" /> Quyosh
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#924B15] border border-dashed" /> AI Prognoz
            </span>
          </div>
        </div>

        <div className="h-72 w-full pt-4 relative">
          {loading && (
            <div className="absolute inset-0 bg-white/50 backdrop-blur-xs flex items-center justify-center z-10">
              <div className="w-8 h-8 border-3 border-primary-container border-t-transparent rounded-full animate-spin" />
            </div>
          )}

          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={hourlyTrend.data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="colorGrid" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#FF7A2F" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#FF7A2F" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorSolar" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00AEDD" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#00AEDD" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="time" stroke="#8C7166" fontSize={11} tickLine={false} />
              <YAxis stroke="#8C7166" fontSize={11} tickLine={false} />
              <Tooltip
                contentStyle={{ backgroundColor: '#FFFFFF', borderRadius: '12px', border: '1px solid #DFC0B2' }}
              />
              <Area type="monotone" dataKey="grid" name="Tarmoq (kWh)" stroke="#FF7A2F" strokeWidth={2} fillOpacity={1} fill="url(#colorGrid)" />
              <Area type="monotone" dataKey="solar" name="Quyosh (kWh)" stroke="#00AEDD" strokeWidth={2} fillOpacity={1} fill="url(#colorSolar)" />
              <Area type="monotone" dataKey="forecast" name="AI Prognoz" stroke="#924B15" strokeDasharray="4 4" strokeWidth={2} fillOpacity={0} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Category Breakdown & Peak Hour Analysis */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Category Breakdown Pie */}
        <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm space-y-4">
          <h3 className="text-base font-semibold text-on-surface flex items-center gap-2">
            <span className="material-symbols-outlined text-primary-container">pie_chart</span>
            Tizimlar Bo'yicha Sarf Taqsimoti (DB Qurilmalar)
          </h3>

          <div className="h-60 flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={85}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {categories.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-2 pt-2 border-t border-outline-variant/15">
            {categories.map(cat => (
              <div key={cat.name} className="flex items-center gap-2">
                <span className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: cat.color }} />
                <span className="text-xs text-on-surface truncate">{cat.name}: <strong>{cat.value}%</strong></span>
              </div>
            ))}
          </div>
        </div>

        {/* Peak Hours & AI Anomaly Card */}
        <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm space-y-4 flex flex-col justify-between">
          <div>
            <h3 className="text-base font-semibold text-on-surface flex items-center gap-2">
              <span className="material-symbols-outlined text-red-500">warning</span>
              Pik Yuklama Tahlili va Anomaliyalar
            </h3>

            <div className="mt-4 p-4 rounded-xl bg-amber-50 border border-amber-200 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-amber-800">Pik Soatlari Diagnostikasi</span>
                <span className="text-[10px] font-bold bg-amber-200 text-amber-900 px-2 py-0.5 rounded-full">14:00 - 17:00</span>
              </div>
              <p className="text-xs text-amber-900 leading-relaxed">
                Tushki vaqtda HVAC tizimi pik rejimda ishlashi sababli elektr sarfi 56.1 kW ga yetmoqda. Quyosh paneli generatsiyasi esa shu paytda 18.4 kW ni qoplaydi.
              </p>
            </div>

            <div className="mt-4 p-4 rounded-xl bg-sky-50 border border-sky-200 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-sky-800">AI Avto-Tavsiya</span>
                <span className="text-[10px] font-bold bg-sky-200 text-sky-900 px-2 py-0.5 rounded-full">Batareya Rejimi</span>
              </div>
              <p className="text-xs text-sky-900 leading-relaxed">
                14:00 dan 17:00 gacha BESS zaxira batareyasidan 15 kW quvvat uzatish orqali tarmoq pik xarajatini 25% ga kamaytirish mumkin.
              </p>
            </div>
          </div>

          <button className="w-full py-2.5 bg-primary-container text-white font-semibold text-xs rounded-xl shadow-xs hover:bg-primary-container/90 transition-all">
            Pik Rejimini Optimizatsiyalash
          </button>
        </div>
      </div>
    </div>
  );
}
