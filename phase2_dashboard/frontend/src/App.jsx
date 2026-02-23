import React, { useState, useEffect } from "react";
import Sidebar from "./components/Sidebar";
import Navbar from "./components/Navbar";
import SummaryCards from "./components/SummaryCards";
import AnomalyTrendChart from "./components/AnomalyTrendChart";
import NormalVsAnomalousPie from "./components/PieChart";
import ConfidenceBarChart from "./components/ConfidenceBarChart";
import HeatmapChart from "./components/HeatmapChart";
import VideoUploadPanel from "./components/VideoUploadPanel";
import EventLogsTable from "./components/EventLogsTable";
import AlertBanner from "./components/AlertBanner";
import useWebSocket from "./hooks/useWebSocket";
import { getStats, getTrend } from "./services/api";

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [stats, setStats] = useState(null);
  const [trend, setTrend] = useState([]);
  const [alertEvent, setAlertEvent] = useState(null);

  const { events, connected } = useWebSocket();
  const latestEvent = events[0] || null;

  // Fetch stats on load and every 30 seconds
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, trendRes] = await Promise.all([
          getStats(),
          getTrend(24),
        ]);
        setStats(statsRes.data);
        setTrend(trendRes.data);
      } catch (err) {
        console.error("Failed to fetch dashboard data:", err);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  // Show alert on new anomaly
  useEffect(() => {
    if (latestEvent?.prediction === "Anomalous") {
      setAlertEvent(latestEvent);
    }
  }, [latestEvent]);

  return (
    <div className="flex min-h-screen bg-dark-900">
      {/* Sidebar */}
      <Sidebar active={activePage} onNavigate={setActivePage} />

      {/* Main Content */}
      <div className="flex-1 ml-64">
        {/* Navbar */}
        <Navbar connected={connected} latestEvent={latestEvent} />

        {/* Page Content */}
        <main className="p-6 space-y-6">
          {/* Alert Banner */}
          <AlertBanner
            event={alertEvent}
            onDismiss={() => setAlertEvent(null)}
          />

          {activePage === "dashboard" && (
            <>
              {/* Summary Cards */}
              <SummaryCards stats={stats} />

              {/* Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <AnomalyTrendChart data={trend} />
                <NormalVsAnomalousPie stats={stats} />
              </div>

              {/* Second Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <ConfidenceBarChart events={events} />
                <HeatmapChart cameraStats={stats?.camera_stats} />
              </div>

              {/* Upload & Analyze */}
              <VideoUploadPanel />

              {/* Logs Table */}
              <EventLogsTable />
            </>
          )}

          {activePage === "analytics" && (
            <div className="space-y-6">
              <SummaryCards stats={stats} />
              <AnomalyTrendChart data={trend} />
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <ConfidenceBarChart events={events} />
                <NormalVsAnomalousPie stats={stats} />
              </div>
              <HeatmapChart cameraStats={stats?.camera_stats} />
            </div>
          )}

          {activePage === "upload" && (
            <VideoUploadPanel />
          )}

          {activePage === "logs" && <EventLogsTable />}

          {activePage === "settings" && (
            <div className="bg-dark-800 rounded-xl p-8 border border-dark-700">
              <h3 className="text-lg font-semibold text-white mb-4">
                Settings
              </h3>
              <div className="space-y-4 text-sm text-gray-400">
                <div className="flex items-center justify-between py-3 border-b border-dark-700">
                  <span>Model Version</span>
                  <span className="text-white">QNN v2.0 — 94% Accuracy</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-dark-700">
                  <span>Architecture</span>
                  <span className="text-white">8 Qubits · 5 Layers</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-dark-700">
                  <span>Database</span>
                  <span className="text-white">AWS DynamoDB</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-dark-700">
                  <span>Anomaly Threshold</span>
                  <span className="text-white">0.50</span>
                </div>
                <div className="flex items-center justify-between py-3 border-b border-dark-700">
                  <span>WebSocket</span>
                  <span className={connected ? "text-green-400" : "text-red-400"}>
                    {connected ? "Connected" : "Disconnected"}
                  </span>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
