import React from 'react';

export default function AIRecommendationCard({ recommendation, onApply }) {
  return (
    <div className="bg-surface-container-lowest border border-primary-container/30 rounded-xl p-4 shadow-sm relative overflow-hidden">
      <div className="absolute top-0 right-0 w-24 h-24 bg-primary-container/5 rounded-full -mr-8 -mt-8 pointer-events-none" />
      
      <div className="flex items-start gap-3">
        <div className="w-10 h-10 rounded-full bg-primary-container/15 flex items-center justify-center text-primary-container shrink-0">
          <span className="material-symbols-outlined text-2xl">auto_awesome</span>
        </div>

        <div className="flex-1">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-sm text-on-surface">{recommendation.title}</h4>
            <span className="text-xs font-bold text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">
              +{recommendation.potentialSavings}
            </span>
          </div>

          <p className="text-xs text-on-surface-variant mt-1 leading-relaxed">
            {recommendation.description}
          </p>

          <div className="flex items-center justify-between mt-3 pt-2 border-t border-outline-variant/20">
            <span className="text-[11px] font-medium text-on-surface-variant/80">
              Ta'sir darajasi: <strong className="text-primary-container">{recommendation.impact}</strong>
            </span>

            <button
              onClick={() => onApply(recommendation.id)}
              disabled={recommendation.applied}
              className={`text-xs font-semibold px-3 py-1.5 rounded-lg transition-all ${
                recommendation.applied
                  ? 'bg-emerald-600 text-white cursor-default'
                  : 'bg-primary-container text-white hover:bg-primary-container/90 active:scale-95 shadow-xs'
              }`}
            >
              {recommendation.applied ? '✓ Qo\'llandi' : 'Tavsiyani qo\'llash'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
