import React, { useState, useEffect } from 'react';
import Toggle from '../components/Toggle';
import { fetchDevices, updateDeviceState } from '../services/api';
import { telemetryWS } from '../services/websocket';

export default function ControlPanel() {
  const [selectedCategory, setSelectedCategory] = useState('Barcha');
  const [targetTemp, setTargetTemp] = useState(23);
  const [emergencyCutoff, setEmergencyCutoff] = useState(false);
  const [autoSchedule, setAutoSchedule] = useState(true);
  const [loading, setLoading] = useState(true);

  const [systems, setSystems] = useState([
    { id: 1, name: 'Sovitish tizimi (HVAC Chiller)', category: 'HVAC', active: true, load: 70, temp: 23, icon: 'ac_unit' },
    { id: 2, name: 'Isitish tizimi (Kotyol A)', category: 'HVAC', active: false, load: 0, temp: 18, icon: 'local_fire_department' },
    { id: 3, name: 'Bino LED Yoritgichlar 1-Qavat', category: 'Yoritish', active: true, load: 60, dim: 60, icon: 'lightbulb' },
    { id: 4, name: 'Quyosh Inverteri #1 (Roof 50kW)', category: 'Quyosh', active: true, load: 85, icon: 'solar_power' },
    { id: 5, name: 'BESS Batareya Zaxira Tizimi', category: 'Batareya', active: true, load: 78, icon: 'battery_charging_full' },
  ]);

  // Load real devices from Backend DB & subscribe to real-time WebSocket stream
  useEffect(() => {
    async function loadRealDevices() {
      try {
        const deviceList = await fetchDevices();
        if (deviceList && deviceList.length > 0) {
          setSystems(prev =>
            prev.map(defaultSys => {
              const matched = deviceList.find(d => d.id === defaultSys.id || d.name === defaultSys.name);
              if (matched) {
                return {
                  ...defaultSys,
                  id: matched.id,
                  active: matched.status,
                  load: matched.status ? (matched.powerKw > 0 ? Math.min(100, Math.round((matched.powerKw / 25) * 100)) : 50) : 0,
                  temp: matched.targetTemp || defaultSys.temp
                };
              }
              return defaultSys;
            })
          );

          const hvac = deviceList.find(d => d.category === 'HVAC' && d.targetTemp);
          if (hvac && hvac.targetTemp) {
            setTargetTemp(hvac.targetTemp);
          }
        }
      } catch (err) {
        console.warn("Could not fetch real devices for ControlPanel, using current state.");
      } finally {
        setLoading(false);
      }
    }
    loadRealDevices();

    // Real-Time WebSocket stream listener
    telemetryWS.connect();
    const unsubscribe = telemetryWS.addListener((wsMessage) => {
      if (wsMessage && wsMessage.event_type === 'DEVICE_STATE_CHANGED') {
        setSystems(prev =>
          prev.map(sys =>
            sys.id === wsMessage.device_id
              ? {
                  ...sys,
                  active: wsMessage.is_active,
                  load: wsMessage.is_active ? (wsMessage.power_rating_kw > 0 ? Math.min(100, Math.round((wsMessage.power_rating_kw / 25) * 100)) : 50) : 0
                }
              : sys
          )
        );
      }
    });

    return () => unsubscribe();
  }, []);

  // Real API Toggle with Optimistic UI Update & Error Rollback
  const handleToggleSystem = async (id) => {
    const currentSys = systems.find(s => s.id === id);
    if (!currentSys) return;

    const newActive = !currentSys.active;
    const previousState = [...systems];

    // 1. Optimistic Update (Immediate UI response)
    setSystems(prev =>
      prev.map(s => (s.id === id ? { ...s, active: newActive, load: newActive ? 70 : 0 } : s))
    );

    // 2. Persist to Backend DB via PATCH /api/devices/{id}
    try {
      await updateDeviceState(id, newActive);
    } catch (err) {
      console.error(`Failed to update device ${id} state on server. Rolling back UI.`, err);
      // Rollback UI on network error
      setSystems(previousState);
    }
  };

  // Thermostat Temp Slider Handler connected to API
  const handleTempChange = async (newTemp) => {
    setTargetTemp(newTemp);
    const hvacSys = systems.find(s => s.category === 'HVAC');
    if (hvacSys) {
      try {
        await updateDeviceState(hvacSys.id, hvacSys.active, newTemp);
      } catch (err) {
        console.warn("Could not update target temp on backend.");
      }
    }
  };

  const filteredSystems = selectedCategory === 'Barcha'
    ? systems
    : systems.filter(s => s.category === selectedCategory);

  return (
    <div className="max-w-7xl mx-auto space-y-6 pb-20 md:pb-8">
      {/* Header & Subtitle */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-xl md:text-2xl font-bold text-on-surface">Boshqaruv Paneli 🎛️</h2>
          <p className="text-xs text-on-surface-variant">Bino qurilmalari, harorat va AI avtomatlashtirish rejimlari</p>
        </div>

        {/* Emergency Cut-off Button */}
        <button
          onClick={() => setEmergencyCutoff(!emergencyCutoff)}
          className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition-all shadow-sm ${
            emergencyCutoff
              ? 'bg-red-600 text-white ring-4 ring-red-200 animate-pulse'
              : 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100'
          }`}
        >
          <span className="material-symbols-outlined text-base">warning</span>
          {emergencyCutoff ? '⚠️ FAVQULODDA O\'CHIRISH FAOL' : 'Favqulodda O\'chirish'}
        </button>
      </div>

      {/* Category Pills Selector */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-hide">
        {['Barcha', 'HVAC', 'Yoritish', 'Quyosh', 'Batareya'].map(cat => (
          <button
            key={cat}
            onClick={() => setSelectedCategory(cat)}
            className={`px-4 py-2 rounded-full text-xs font-semibold whitespace-nowrap transition-all ${
              selectedCategory === cat
                ? 'bg-primary-container text-white shadow-xs'
                : 'bg-surface-container-lowest text-on-surface-variant border border-outline-variant/30 hover:bg-surface-container'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Smart Thermostat & Global Controls Card */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Thermostat Widget */}
        <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm flex flex-col justify-between">
          <div className="flex justify-between items-center mb-3">
            <h3 className="text-sm font-semibold text-on-surface flex items-center gap-1.5">
              <span className="material-symbols-outlined text-primary-container">thermostat</span>
              Smart Termostat Havo Harorati
            </h3>
            <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">ECO 23°C</span>
          </div>

          <div className="my-4 text-center">
            <span className="text-5xl font-extrabold text-on-surface tracking-tight">{targetTemp}°C</span>
            <p className="text-xs text-on-surface-variant mt-1">AI Optimal Tavsiyasi: 24°C</p>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-xs text-on-surface-variant">
              <span>18°C</span>
              <span>24°C (ECO)</span>
              <span>30°C</span>
            </div>
            <input
              type="range"
              min="18"
              max="30"
              value={targetTemp}
              onChange={(e) => handleTempChange(Number(e.target.value))}
              className="w-full accent-primary-container h-2 bg-surface-container rounded-lg cursor-pointer"
            />
          </div>
        </div>

        {/* AI Schedule Automation Widget */}
        <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex justify-between items-center mb-2">
              <h3 className="text-sm font-semibold text-on-surface flex items-center gap-1.5">
                <span className="material-symbols-outlined text-sky-600">schedule</span>
                AI Avto-Jadval & Timers
              </h3>
              <Toggle
                enabled={autoSchedule}
                onChange={setAutoSchedule}
              />
            </div>
            <p className="text-xs text-on-surface-variant leading-relaxed">
              Ish vaqti tugagandan so'ng (18:00+) yoritish va ikkilamchi HVAC quvvatini avtomatik 40% ga pasaytirish rejimi.
            </p>
          </div>

          <div className="mt-4 pt-3 border-t border-outline-variant/15 flex items-center justify-between text-xs">
            <span className="text-on-surface-variant">Keyingi Taymer: <strong>18:00 (Kamaytirish)</strong></span>
            <span className="text-emerald-700 font-semibold bg-emerald-100 px-2 py-0.5 rounded-full">Faol</span>
          </div>
        </div>

        {/* Battery BESS Strategy Widget */}
        <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-semibold text-on-surface flex items-center gap-1.5 mb-2">
              <span className="material-symbols-outlined text-amber-600">battery_charging_full</span>
              BESS Zaxira Strategiyasi
            </h3>
            <p className="text-xs text-on-surface-variant leading-relaxed">
              Arzon elektr soatlarida batareyani to'ldirib, tarmoq pik soatlarida avtomatik tarmoqqa uzatish.
            </p>
          </div>

          <div className="mt-4 pt-3 border-t border-outline-variant/15 flex items-center justify-between text-xs">
            <span className="text-on-surface-variant">Batareya: <strong>78% (Zaxira)</strong></span>
            <button className="px-3 py-1 bg-surface-container text-on-surface font-semibold rounded-lg hover:bg-surface-container-high">
              Rejimni Sozlash
            </button>
          </div>
        </div>
      </div>

      {/* Interactive System List */}
      <div className="bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/20 shadow-sm space-y-4">
        <h3 className="text-base font-semibold text-on-surface">Tizim Qurilmalari Ro'yxati</h3>

        <div className="divide-y divide-outline-variant/15">
          {filteredSystems.map(sys => (
            <div key={sys.id} className={`py-4 space-y-3 transition-opacity ${emergencyCutoff ? 'opacity-40 pointer-events-none' : ''}`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${
                    sys.active ? 'bg-primary-container/15 text-primary-container' : 'bg-gray-200 text-gray-400'
                  }`}>
                    <span className="material-symbols-outlined text-2xl">{sys.icon}</span>
                  </div>
                  <div>
                    <h4 className="text-sm font-semibold text-on-surface">{sys.name}</h4>
                    <p className="text-xs text-on-surface-variant">
                      Kategoriya: {sys.category} • {sys.active ? '● Ishlamoqda' : '○ To\'xtatilgan'}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-4">
                  <span className="text-sm font-bold text-on-surface">{sys.load}% Yuklama</span>
                  <Toggle
                    enabled={sys.active}
                    onChange={() => handleToggleSystem(sys.id)}
                  />
                </div>
              </div>

              {/* Progress bar indicator */}
              <div className="flex items-center gap-3">
                <span className="text-xs text-on-surface-variant w-24 shrink-0">Hozirgi quvvat:</span>
                <div className="flex-1 h-2 bg-surface-container rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      sys.active ? 'bg-primary-container' : 'bg-gray-300'
                    }`}
                    style={{ width: `${sys.load}%` }}
                  />
                </div>
                <span className="text-xs font-semibold text-on-surface w-10 text-right">{sys.load}%</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
