import React from "react";
import { FiBell, FiWifi, FiWifiOff } from "react-icons/fi";

export default function Navbar({ connected, latestEvent }) {
  return (
    <header className="h-16 bg-dark-800 border-b border-dark-700 flex items-center justify-between px-6">
      <div>
        <h2 className="text-lg font-semibold text-white">
          Live Monitoring Dashboard
        </h2>
        <p className="text-xs text-gray-400">
          Real-time traffic anomaly detection
        </p>
      </div>

      <div className="flex items-center gap-4">
        {/* Connection indicator */}
        <div
          className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${
            connected
              ? "bg-green-900/30 text-green-400"
              : "bg-red-900/30 text-red-400"
          }`}
        >
          {connected ? (
            <FiWifi className="text-sm" />
          ) : (
            <FiWifiOff className="text-sm" />
          )}
          {connected ? "Live" : "Disconnected"}
        </div>

        {/* Alert bell */}
        <button className="relative p-2 rounded-lg hover:bg-dark-700 transition-colors">
          <FiBell className="text-lg text-gray-400" />
          {latestEvent?.prediction === "Anomalous" && (
            <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full anomaly-pulse" />
          )}
        </button>
      </div>
    </header>
  );
}
