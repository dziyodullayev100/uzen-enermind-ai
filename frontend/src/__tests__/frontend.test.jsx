/**
 * MODUL 4 — FRONTEND TESTLARI
 * EnerMind AI (UZEN)
 *
 * 4.1  Unit: MetricCard
 * 4.2  Unit: Toggle
 * 4.3  Unit: AIRecommendationCard
 * 4.4  Unit: api.js — real/mock fallback mexanizmi
 * 4.5  Integration: Navigation (route o'tishlar)
 */

import React from 'react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';

import MetricCard from '../components/MetricCard';
import Toggle from '../components/Toggle';
import AIRecommendationCard from '../components/AIRecommendationCard';
import Navigation from '../components/Navigation';

// ─── api.js mock uchun real modul import
import * as api from '../services/api';

// ============================================================
// 4.1 — UNIT: MetricCard
// ============================================================

describe('MetricCard', () => {
  const baseProps = {
    title: 'Joriy Yuklanish',
    value: '42.8',
    unit: 'kW',
    subtitle: 'Real vaqtda',
  };

  it('title matnini ko\'rsatishi kerak', () => {
    render(<MetricCard {...baseProps} />);
    expect(screen.getByText('Joriy Yuklanish')).toBeInTheDocument();
  });

  it('value va unit ni to\'g\'ri ko\'rsatishi kerak', () => {
    render(<MetricCard {...baseProps} />);
    expect(screen.getByText('42.8')).toBeInTheDocument();
    expect(screen.getByText('kW')).toBeInTheDocument();
  });

  it('subtitle mavjud bo\'lsa ko\'rsatishi kerak', () => {
    render(<MetricCard {...baseProps} />);
    expect(screen.getByText('Real vaqtda')).toBeInTheDocument();
  });

  it('icon prop berilsa icon render qilishi kerak', () => {
    render(<MetricCard {...baseProps} icon="bolt" />);
    expect(screen.getByText('bolt')).toBeInTheDocument();
  });

  it('icon yo\'q bo\'lsa icon container ko\'rinmasligi kerak', () => {
    render(<MetricCard {...baseProps} />);
    expect(screen.queryByText('bolt')).not.toBeInTheDocument();
  });

  it('badge berilsa ko\'rsatishi kerak', () => {
    render(<MetricCard {...baseProps} badge="+5%" badgeType="positive" />);
    expect(screen.getByText('+5%')).toBeInTheDocument();
  });

  it('badge yo\'q bo\'lsa ko\'rinmasligi kerak', () => {
    render(<MetricCard {...baseProps} />);
    const badges = screen.queryByText(/\+/);
    expect(badges).not.toBeInTheDocument();
  });

  it('badgeType="positive" — yashil rang sinfi bo\'lishi kerak', () => {
    render(<MetricCard {...baseProps} badge="OK" badgeType="positive" />);
    const badge = screen.getByText('OK');
    expect(badge).toHaveClass('bg-emerald-100', 'text-emerald-700');
  });

  it('badgeType="warning" — sariq rang sinfi bo\'lishi kerak', () => {
    render(<MetricCard {...baseProps} badge="Diqqat" badgeType="warning" />);
    const badge = screen.getByText('Diqqat');
    expect(badge).toHaveClass('bg-amber-100', 'text-amber-700');
  });

  it('unit yo\'q bo\'lsa unit elementi ko\'rinmasligi kerak', () => {
    render(<MetricCard title="Test" value="100" />);
    expect(screen.queryByText('kW')).not.toBeInTheDocument();
  });

  it('subtitle yo\'q bo\'lsa subtitle ko\'rinmasligi kerak', () => {
    render(<MetricCard title="Test" value="100" />);
    expect(screen.queryByText('Real vaqtda')).not.toBeInTheDocument();
  });

  it('raqamli value ni to\'g\'ri ko\'rsatishi kerak', () => {
    render(<MetricCard title="Narx" value={145200} unit="so'm" />);
    expect(screen.getByText('145200')).toBeInTheDocument();
  });
});

// ============================================================
// 4.2 — UNIT: Toggle
// ============================================================

describe('Toggle', () => {
  it('label berilsa ko\'rsatishi kerak', () => {
    render(<Toggle enabled={false} onChange={() => {}} label="HVAC" />);
    expect(screen.getByText('HVAC')).toBeInTheDocument();
  });

  it('description berilsa ko\'rsatishi kerak', () => {
    render(<Toggle enabled={false} onChange={() => {}} label="Yoritish" description="LED 1-qavat" />);
    expect(screen.getByText('LED 1-qavat')).toBeInTheDocument();
  });

  it('enabled=false holida knopka yashil bo\'lmasligi kerak', () => {
    render(<Toggle enabled={false} onChange={() => {}} label="Test" />);
    const btn = screen.getByRole('button');
    expect(btn).not.toHaveClass('bg-primary-container');
    expect(btn).toHaveClass('bg-gray-300');
  });

  it('enabled=true holida knopka yashil bo\'lishi kerak', () => {
    render(<Toggle enabled={true} onChange={() => {}} label="Test" />);
    const btn = screen.getByRole('button');
    expect(btn).toHaveClass('bg-primary-container');
  });

  it('knopkaga bosilganda onChange(!enabled) chaqirilishi kerak', async () => {
    const onChange = vi.fn();
    render(<Toggle enabled={false} onChange={onChange} label="Test" />);
    await userEvent.click(screen.getByRole('button'));
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('enabled=true holida bosilganda onChange(false) chaqirilishi kerak', async () => {
    const onChange = vi.fn();
    render(<Toggle enabled={true} onChange={onChange} label="Test" />);
    await userEvent.click(screen.getByRole('button'));
    expect(onChange).toHaveBeenCalledWith(false);
  });

  it('onChange bir marta chaqirilishi kerak (debounce yo\'q)', async () => {
    const onChange = vi.fn();
    render(<Toggle enabled={false} onChange={onChange} label="Test" />);
    await userEvent.click(screen.getByRole('button'));
    expect(onChange).toHaveBeenCalledTimes(1);
  });

  it('label va description yo\'q bo\'lsa — faqat knopka ko\'rinishi kerak', () => {
    render(<Toggle enabled={false} onChange={() => {}} />);
    expect(screen.queryByRole('heading')).not.toBeInTheDocument();
    expect(screen.getByRole('button')).toBeInTheDocument();
  });

  it('knopka type="button" bo\'lishi kerak (form submit oldini olish)', () => {
    render(<Toggle enabled={false} onChange={() => {}} label="Test" />);
    expect(screen.getByRole('button')).toHaveAttribute('type', 'button');
  });

  it('slider enabled=true holida o\'ngga ko\'chishi kerak', () => {
    render(<Toggle enabled={true} onChange={() => {}} label="Test" />);
    const slider = screen.getByRole('button').querySelector('span');
    expect(slider).toHaveClass('translate-x-5');
  });

  it('slider enabled=false holida chapda qolishi kerak', () => {
    render(<Toggle enabled={false} onChange={() => {}} label="Test" />);
    const slider = screen.getByRole('button').querySelector('span');
    expect(slider).toHaveClass('translate-x-0');
  });
});

// ============================================================
// 4.3 — UNIT: AIRecommendationCard
// ============================================================

describe('AIRecommendationCard', () => {
  const mockRec = {
    id: 1,
    title: 'HVAC haroratini 1°C ga oshirish',
    description: 'Pik soatlarda tejash mumkin.',
    potentialSavings: "18,500 so'm / kun",
    impact: 'Yuqori',
    type: 'hvac',
    applied: false,
  };

  it('tavsiya sarlavhasini ko\'rsatishi kerak', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByText('HVAC haroratini 1°C ga oshirish')).toBeInTheDocument();
  });

  it('tavsif matnini ko\'rsatishi kerak', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByText('Pik soatlarda tejash mumkin.')).toBeInTheDocument();
  });

  it('potentialSavings ni ko\'rsatishi kerak (+ belgisi bilan)', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByText("+18,500 so'm / kun")).toBeInTheDocument();
  });

  it('impact darajasini ko\'rsatishi kerak', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByText('Yuqori')).toBeInTheDocument();
  });

  it('applied=false holida "Tavsiyani qo\'llash" knopkasi ko\'rinishi kerak', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByText("Tavsiyani qo'llash")).toBeInTheDocument();
  });

  it('applied=true holida "✓ Qo\'llandi" ko\'rinishi kerak', () => {
    render(<AIRecommendationCard recommendation={{ ...mockRec, applied: true }} onApply={() => {}} />);
    expect(screen.getByText("✓ Qo'llandi")).toBeInTheDocument();
  });

  it('applied=true holida knopka disabled bo\'lishi kerak', () => {
    render(<AIRecommendationCard recommendation={{ ...mockRec, applied: true }} onApply={() => {}} />);
    expect(screen.getByRole('button')).toBeDisabled();
  });

  it('applied=false holida knopka faol bo\'lishi kerak', () => {
    render(<AIRecommendationCard recommendation={mockRec} onApply={() => {}} />);
    expect(screen.getByRole('button')).not.toBeDisabled();
  });

  it('"Tavsiyani qo\'llash" bosilganda onApply(id) chaqirilishi kerak', async () => {
    const onApply = vi.fn();
    render(<AIRecommendationCard recommendation={mockRec} onApply={onApply} />);
    await userEvent.click(screen.getByRole('button'));
    expect(onApply).toHaveBeenCalledWith(1);
  });

  it('onApply faqat bir marta chaqirilishi kerak', async () => {
    const onApply = vi.fn();
    render(<AIRecommendationCard recommendation={mockRec} onApply={onApply} />);
    await userEvent.click(screen.getByRole('button'));
    expect(onApply).toHaveBeenCalledTimes(1);
  });

  it('applied=true holida onApply chaqirilmasligi kerak (button disabled)', async () => {
    const onApply = vi.fn();
    render(<AIRecommendationCard recommendation={{ ...mockRec, applied: true }} onApply={onApply} />);
    await userEvent.click(screen.getByRole('button'));
    expect(onApply).not.toHaveBeenCalled();
  });
});

// ============================================================
// 4.4 — UNIT: api.js — real/mock fallback mexanizmi
// ============================================================

describe('api.js — real/mock fallback', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    global.fetch = vi.fn();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  // --- mockDashboardData tuzilmasi ---

  it('mockDashboardData.overview barcha talab qilinadigan maydonlarga ega bo\'lishi kerak', () => {
    const { overview } = api.mockDashboardData;
    expect(overview).toHaveProperty('currentLoadKw');
    expect(overview).toHaveProperty('todayCostUzs');
    expect(overview).toHaveProperty('solarPowerKw');
    expect(overview).toHaveProperty('gridPowerKw');
    expect(overview).toHaveProperty('batteryPercent');
    expect(overview).toHaveProperty('efficiencyScore');
  });

  it('mockDashboardData.aiRecommendations kamida 1 ta tavsiyaga ega bo\'lishi kerak', () => {
    expect(api.mockDashboardData.aiRecommendations.length).toBeGreaterThan(0);
  });

  it('mockDashboardData.devices kamida 1 ta qurilmaga ega bo\'lishi kerak', () => {
    expect(api.mockDashboardData.devices.length).toBeGreaterThan(0);
  });

  // --- fetchDashboardData: backend mavjud holat ---

  it('fetchDashboardData: backend OK bo\'lganda real summary ma\'lumotni qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        current_load_kw: 55.5,
        today_cost_uzs: 200000,
        solar_power_kw: 20.0,
        grid_power_kw: 35.5,
        efficiency_score: 88,
      }),
    });

    const result = await api.fetchDashboardData();
    expect(result.overview.currentLoadKw).toBe(55.5);
    expect(result.overview.todayCostUzs).toBe(200000);
    expect(result.overview.solarPowerKw).toBe(20.0);
  });

  it('fetchDashboardData: backend OK bo\'lganda isSystemLive() true qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        current_load_kw: 10, today_cost_uzs: 0,
        solar_power_kw: 0, grid_power_kw: 10, efficiency_score: 90,
      }),
    });
    await api.fetchDashboardData();
    expect(api.isSystemLive()).toBe(true);
  });

  it('fetchDashboardData: network xatosida mockDashboardData qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('Network Error'));

    const result = await api.fetchDashboardData();
    expect(result).toEqual(api.mockDashboardData);
  });

  it('fetchDashboardData: backend 500 qaytarsa mock data qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 500 });

    const result = await api.fetchDashboardData();
    expect(result).toEqual(api.mockDashboardData);
  });

  // --- fetchDevices: backend mavjud holat ---

  it('fetchDevices: backend OK bo\'lganda qurilmalar ro\'yxatini qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ([
        { id: 10, name: 'HVAC Test', category: 'HVAC', is_active: true, power_rating_kw: 15.0, target_temp: 23 }
      ]),
    });

    const devices = await api.fetchDevices();
    expect(devices).toHaveLength(1);
    expect(devices[0].id).toBe(10);
    expect(devices[0].name).toBe('HVAC Test');
    expect(devices[0].status).toBe(true);
    expect(devices[0].powerKw).toBe(15.0);
  });

  it('fetchDevices: qurilma maydonlarini to\'g\'ri map qilishi kerak (snake_case → camelCase)', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ([
        { id: 1, name: 'Test', category: 'Solar', is_active: false, power_rating_kw: 5.5, target_temp: null }
      ]),
    });

    const [device] = await api.fetchDevices();
    expect(device).toHaveProperty('status', false);
    expect(device).toHaveProperty('powerKw', 5.5);
    expect(device).toHaveProperty('targetTemp', null);
  });

  it('fetchDevices: network xatosida mock qurilmalar qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('Connection refused'));

    const devices = await api.fetchDevices();
    expect(devices).toEqual(api.mockDashboardData.devices);
  });

  it('fetchDevices: backend 404 qaytarsa mock qurilmalar qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({ ok: false, status: 404 });

    const devices = await api.fetchDevices();
    expect(devices).toEqual(api.mockDashboardData.devices);
  });

  // --- fetchAIRecommendations: fallback ---

  it('fetchAIRecommendations: AI xizmat OK bo\'lganda real tavsiyalar qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        recommendations: [
          {
            id: 99,
            title: 'AI Tavsiyasi',
            description: 'Test tavsiya',
            potential_savings_uzs: '5000 so\'m',
            impact: 'Past',
            type: 'hvac',
          }
        ]
      }),
    });

    const recs = await api.fetchAIRecommendations(1);
    expect(recs).toHaveLength(1);
    expect(recs[0].id).toBe(99);
    expect(recs[0].title).toBe('AI Tavsiyasi');
    expect(recs[0].applied).toBe(false);
  });

  it('fetchAIRecommendations: AI xizmat ishlamasa mock tavsiyalar qaytarishi kerak', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('AI service offline'));

    const recs = await api.fetchAIRecommendations(1);
    expect(recs).toEqual(api.mockDashboardData.aiRecommendations);
  });

  it('fetchAIRecommendations: potentialSavings maydonini to\'g\'ri map qilishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        recommendations: [{
          id: 1, title: 'T', description: 'D',
          potential_savings_uzs: '10,000 so\'m', impact: 'Yuqori', type: 'solar'
        }]
      }),
    });
    const [rec] = await api.fetchAIRecommendations(1);
    expect(rec.potentialSavings).toBe("10,000 so'm");
  });

  // --- updateDeviceState ---

  it('updateDeviceState: PATCH so\'rovini to\'g\'ri yuborishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: 5, is_active: false }),
    });

    await api.updateDeviceState(5, false);
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/devices/5'),
      expect.objectContaining({ method: 'PATCH' })
    );
  });

  it('updateDeviceState: so\'rov body JSON formatida bo\'lishi kerak', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({}),
    });

    await api.updateDeviceState(3, true, 24);
    const [, opts] = global.fetch.mock.calls[0];
    const body = JSON.parse(opts.body);
    expect(body.is_active).toBe(true);
    expect(body.target_temp).toBe(24);
  });
});

// ============================================================
// 4.5 — INTEGRATION: Navigation + Router sahifalar
// ============================================================

// Navigation'ni MemoryRouter ichida render qilish uchun yordamchi
const renderWithRouter = (initialPath = '/home') =>
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/*" element={<Navigation />} />
      </Routes>
    </MemoryRouter>
  );

describe('Navigation — render va routing', () => {
  beforeEach(() => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(false);
  });

  it('desktop navbarda barcha 4 ta navItem ko\'rinishi kerak', () => {
    renderWithRouter('/home');
    expect(screen.getAllByText('Asosiy').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Tahlillar').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Boshqaruv').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Kirish').length).toBeGreaterThan(0);
  });

  it('brend nomi "UzEn" ko\'rinishi kerak', () => {
    renderWithRouter('/home');
    expect(screen.getByText('Uz')).toBeInTheDocument();
    expect(screen.getByText('En')).toBeInTheDocument();
  });

  it('"EnerMind AI" tagline ko\'rinishi kerak', () => {
    renderWithRouter('/home');
    expect(screen.getByText('EnerMind AI')).toBeInTheDocument();
  });

  it('isSystemLive()=false holida "Offline / Demo Rejim" ko\'rinishi kerak', () => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(false);
    renderWithRouter('/home');
    expect(screen.getByText('Offline / Demo Rejim')).toBeInTheDocument();
  });

  it('isSystemLive()=true holida "Real Server Ulangan" ko\'rinishi kerak', () => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(true);
    renderWithRouter('/home');
    expect(screen.getByText('Real Server Ulangan')).toBeInTheDocument();
  });

  it('isSystemLive()=false holida "DEMO" badge ko\'rinishi kerak', () => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(false);
    renderWithRouter('/home');
    expect(screen.getByText('DEMO')).toBeInTheDocument();
  });

  it('isSystemLive()=true holida "API" badge ko\'rinishi kerak', () => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(true);
    renderWithRouter('/home');
    expect(screen.getByText('API')).toBeInTheDocument();
  });

  it('offline holida "● Mock Data Ishlatilmoqda" ko\'rinishi kerak', () => {
    vi.spyOn(api, 'isSystemLive').mockReturnValue(false);
    renderWithRouter('/home');
    expect(screen.getByText('● Mock Data Ishlatilmoqda')).toBeInTheDocument();
  });

  it('NavLink linklari to\'g\'ri href bilan ko\'rinishi kerak', () => {
    renderWithRouter('/home');
    const homeLinks = screen.getAllByRole('link', { name: /Asosiy/i });
    expect(homeLinks[0]).toHaveAttribute('href', '/home');
  });

  it('mobile navbarda ham navItem\'lar ko\'rinishi kerak', () => {
    renderWithRouter('/home');
    // Mobile ham desktop ham mavjud — ikkilamchi qidiruv
    const allAsosiy = screen.getAllByText('Asosiy');
    expect(allAsosiy.length).toBeGreaterThanOrEqual(2); // desktop + mobile
  });
});
