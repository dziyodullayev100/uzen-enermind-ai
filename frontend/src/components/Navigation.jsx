import React from 'react';
import { NavLink } from 'react-router-dom';
import { isSystemLive } from '../services/api';

export default function Navigation() {
  const live = isSystemLive();
  const navItems = [
    { path: '/home', label: 'Asosiy', icon: 'dashboard' },
    { path: '/analytics', label: 'Tahlillar', icon: 'analytics' },
    { path: '/control', label: 'Boshqaruv', icon: 'settings_remote' },
    { path: '/splash', label: 'Kirish', icon: 'lock_open' }
  ];

  return (
    <>
      {/* Desktop Side Navigation */}
      <nav className="hidden md:flex flex-col py-6 gap-2 h-screen w-64 fixed left-0 top-0 border-r border-outline-variant bg-surface-container-low z-40">
        <div className="px-6 mb-8 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#FF7A2F] to-[#FFA366] flex items-center justify-center text-white font-bold text-xl shadow-sm">
            ⚡
          </div>
          <div>
            <h1 className="font-bold text-xl leading-tight">
              <span className="text-[#1A1A1A]">Uz</span>
              <span className="text-[#FF7A2F]">En</span>
            </h1>
            <p className="text-xs text-on-surface-variant">EnerMind AI</p>
          </div>
        </div>

        <div className="flex-1 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 mx-3 px-4 py-3 rounded-xl font-medium text-sm transition-all duration-200 ${
                  isActive
                    ? 'bg-primary-container text-on-primary-container font-semibold shadow-sm'
                    : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'
                }`
              }
            >
              <span className="material-symbols-outlined text-[22px]">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </div>

        {/* System Status & Connection Badge */}
        <div className="px-4 pt-4 border-t border-outline-variant/50">
          <div className={`p-3 rounded-xl border flex items-center gap-3 transition-colors ${
            live 
              ? 'bg-emerald-50 border-emerald-200' 
              : 'bg-amber-50 border-amber-200'
          }`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${
              live ? 'bg-emerald-200 text-emerald-800' : 'bg-amber-200 text-amber-900'
            }`}>
              {live ? 'API' : 'DEMO'}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-on-surface truncate">
                {live ? 'Real Server Ulangan' : 'Offline / Demo Rejim'}
              </p>
              <p className={`text-[11px] font-medium truncate ${
                live ? 'text-emerald-700' : 'text-amber-800'
              }`}>
                {live ? '● FastAPI REST Live' : '● Mock Data Ishlatilmoqda'}
              </p>
            </div>
          </div>
        </div>
      </nav>

      {/* Mobile Bottom Navigation Bar */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 h-16 bg-surface-container-lowest border-t border-outline-variant/40 flex justify-around items-center z-50 px-2 shadow-lg">
        {navItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex flex-col items-center justify-center py-1 px-3 rounded-lg text-xs font-medium transition-colors ${
                isActive ? 'text-primary' : 'text-on-surface-variant'
              }`
            }
          >
            <span className="material-symbols-outlined text-2xl">{item.icon}</span>
            <span className="text-[11px] mt-0.5">{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
