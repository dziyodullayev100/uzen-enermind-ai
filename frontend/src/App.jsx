import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import Navigation from './components/Navigation';
import SplashScreen from './pages/SplashScreen';
import HomeOverview from './pages/HomeOverview';
import Analytics from './pages/Analytics';
import ControlPanel from './pages/ControlPanel';

function AppLayout({ children }) {
  const location = useLocation();
  const isSplash = location.pathname === '/splash' || location.pathname === '/';

  if (isSplash) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[#FFF8F4]">
      <Navigation />
      <main className="flex-1 px-4 md:px-8 py-4 md:py-8 md:ml-64 w-full max-w-7xl mx-auto">
        {children}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Router>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/splash" replace />} />
          <Route path="/splash" element={<SplashScreen />} />
          <Route path="/home" element={<HomeOverview />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/control" element={<ControlPanel />} />
          <Route path="*" element={<Navigate to="/home" replace />} />
        </Routes>
      </AppLayout>
    </Router>
  );
}
