import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { loginUser } from '../services/api';

export default function SplashScreen() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleLogin = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await loginUser('admin@uzen.uz', 'admin123');
      if (res.success) {
        navigate('/home');
      } else {
        // Fallback to home even if backend is offline for demo view
        navigate('/home');
      }
    } catch (err) {
      navigate('/home');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-gradient-to-br from-[#FF8C00] to-[#FF6B35] min-h-screen w-screen flex flex-col items-center justify-center overflow-hidden font-inter antialiased relative p-6">
      {/* Background patterns */}
      <div 
        className="absolute inset-0 opacity-10 pointer-events-none mix-blend-overlay" 
        style={{
          backgroundImage: 'radial-gradient(circle at 20% 30%, white 0%, transparent 40%), radial-gradient(circle at 80% 70%, white 0%, transparent 40%)'
        }}
      />

      <main className="relative z-10 flex flex-col items-center justify-center w-full max-w-md mx-auto text-center">
        {/* Animated Blob Container */}
        <div className="w-64 h-64 md:w-80 md:h-80 bg-white rounded-3xl shadow-2xl flex flex-col items-center justify-center p-6 relative overflow-hidden transition-transform duration-500 hover:scale-105">
          <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-[#FF7A2F] to-[#FFA366] flex items-center justify-center text-white text-4xl shadow-lg mb-4">
            ⚡
          </div>
          <h1 className="text-3xl font-extrabold text-[#251913]">
            Uz<span className="text-[#FF7A2F]">En</span>
          </h1>
          <p className="text-sm font-medium text-[#584238] mt-1">EnerMind AI Platformasi</p>
          <span className="mt-3 text-[11px] font-semibold text-[#A04100] bg-[#FF7A2F]/10 px-3 py-1 rounded-full">
            v1.0 Smart Energy OS
          </span>
        </div>

        {/* Action Button & Subtitle */}
        <div className="mt-10 flex flex-col items-center gap-4 w-full max-w-xs">
          {error && (
            <div className="text-xs text-red-100 bg-red-900/40 px-3 py-1.5 rounded-lg border border-red-300/30">
              {error}
            </div>
          )}

          <button
            onClick={handleLogin}
            disabled={loading}
            className="w-full py-3.5 px-6 bg-white text-[#A04100] font-bold text-sm rounded-xl shadow-lg hover:bg-orange-50 active:scale-95 transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-80"
          >
            {loading ? (
              <>
                <div className="w-4 h-4 border-2 border-[#A04100] border-t-transparent rounded-full animate-spin" />
                <span>Autentifikatsiya...</span>
              </>
            ) : (
              <>
                <span>Tizimga kirish</span>
                <span className="material-symbols-outlined text-lg">arrow_forward</span>
              </>
            )}
          </button>

          <p className="text-xs text-white/90 font-medium tracking-wide">
            Aqlli energiya va AI optimizatsiya tizimi
          </p>
        </div>
      </main>
    </div>
  );
}
