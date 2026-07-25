import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import Analytics from '../pages/Analytics';
import * as api from '../services/api';

vi.mock('../services/api', () => ({
  fetchHourlyAnalytics: vi.fn(),
  fetchCategoryBreakdown: vi.fn(),
}));

describe('Analytics Tab Period Switching', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.fetchCategoryBreakdown.mockResolvedValue([
      { name: 'HVAC', value: 45, color: '#FF7A2F' }
    ]);
    api.fetchHourlyAnalytics.mockImplementation(async (period) => ({
      period: period || 'Kunlik',
      total_kwh: 1245,
      solar_share_pct: 43.5,
      peak_kw: 38.2,
      data: [{ time: '00:00', grid: 10, solar: 5, forecast: 12 }]
    }));
  });

  it('fetches Kunlik analytics by default on mount', async () => {
    render(<Analytics />);
    await waitFor(() => {
      expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Kunlik');
    });
  });

  it('fetches Haftalik analytics when Haftalik tab is clicked', async () => {
    render(<Analytics />);
    await waitFor(() => expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Kunlik'));

    const haftalikTab = screen.getByRole('button', { name: 'Haftalik' });
    fireEvent.click(haftalikTab);

    await waitFor(() => {
      expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Haftalik');
    });
  });

  it('fetches Oylik analytics when Oylik tab is clicked', async () => {
    render(<Analytics />);
    await waitFor(() => expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Kunlik'));

    const oylikTab = screen.getByRole('button', { name: 'Oylik' });
    fireEvent.click(oylikTab);

    await waitFor(() => {
      expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Oylik');
    });
  });

  it('fetches Yillik analytics when Yillik tab is clicked', async () => {
    render(<Analytics />);
    await waitFor(() => expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Kunlik'));

    const yillikTab = screen.getByRole('button', { name: 'Yillik' });
    fireEvent.click(yillikTab);

    await waitFor(() => {
      expect(api.fetchHourlyAnalytics).toHaveBeenCalledWith('Yillik');
    });
  });
});
