import React from 'react';

export default function MetricCard({ title, value, unit, subtitle, icon, iconBg = 'rgba(255, 122, 47, 0.1)', badge, badgeType = 'positive' }) {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-sm p-4 flex flex-col justify-between border border-outline-variant/20 hover:border-primary-container/40 transition-all duration-200">
      <div className="flex justify-between items-start mb-2">
        <span className="text-xs font-medium text-on-surface-variant">{title}</span>
        {icon && (
          <div 
            className="w-10 h-10 rounded-full flex items-center justify-center text-primary-container"
            style={{ backgroundColor: iconBg }}
          >
            <span className="material-symbols-outlined text-[22px]">{icon}</span>
          </div>
        )}
      </div>

      <div className="mt-1">
        <div className="flex items-baseline gap-1.5">
          <span className="text-2xl font-bold text-on-surface tracking-tight">{value}</span>
          {unit && <span className="text-xs font-semibold text-on-surface-variant">{unit}</span>}
        </div>

        <div className="flex items-center justify-between mt-2 pt-2 border-t border-outline-variant/15">
          {subtitle && <span className="text-[11px] text-on-surface-variant/80">{subtitle}</span>}
          {badge && (
            <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
              badgeType === 'positive' ? 'bg-emerald-100 text-emerald-700' :
              badgeType === 'warning' ? 'bg-amber-100 text-amber-700' :
              'bg-primary-container/10 text-primary-container'
            }`}>
              {badge}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
