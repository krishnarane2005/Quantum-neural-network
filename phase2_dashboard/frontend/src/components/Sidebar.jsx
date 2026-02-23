import React from "react";
import {
  FiHome,
  FiActivity,
  FiUploadCloud,
  FiFileText,
  FiSettings,
  FiShield,
} from "react-icons/fi";

const menuItems = [
  { icon: FiHome, label: "Dashboard", id: "dashboard" },
  { icon: FiActivity, label: "Analytics", id: "analytics" },
  { icon: FiUploadCloud, label: "Upload & Analyze", id: "upload" },
  { icon: FiFileText, label: "Logs", id: "logs" },
  { icon: FiSettings, label: "Settings", id: "settings" },
];

export default function Sidebar({ active, onNavigate }) {
  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-dark-800 border-r border-dark-700 flex flex-col z-50">
      {/* Logo */}
      <div className="flex items-center gap-3 px-6 py-5 border-b border-dark-700">
        <FiShield className="text-primary text-2xl" />
        <div>
          <h1 className="text-lg font-bold text-white">QNN Traffic</h1>
          <p className="text-xs text-gray-400">Anomaly Dashboard</p>
        </div>
      </div>

      {/* Menu */}
      <nav className="flex-1 py-4">
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = active === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              className={`w-full flex items-center gap-3 px-6 py-3 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-primary/10 text-primary border-r-2 border-primary"
                  : "text-gray-400 hover:text-white hover:bg-dark-700"
              }`}
            >
              <Icon className="text-lg" />
              {item.label}
            </button>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-6 py-4 border-t border-dark-700">
        <p className="text-xs text-gray-500">QNN v2.0 — 94% Accuracy</p>
        <p className="text-xs text-gray-500">8 Qubits · 5 Layers</p>
      </div>
    </aside>
  );
}
