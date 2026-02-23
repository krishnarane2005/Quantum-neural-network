import React from "react";
import {
  FiActivity,
  FiAlertTriangle,
  FiCheckCircle,
  FiPercent,
} from "react-icons/fi";

const cards = [
  {
    key: "total_events",
    label: "Total Events",
    icon: FiActivity,
    color: "text-blue-400",
    bg: "bg-blue-900/20",
  },
  {
    key: "anomalies_detected",
    label: "Anomalies",
    icon: FiAlertTriangle,
    color: "text-red-400",
    bg: "bg-red-900/20",
  },
  {
    key: "normal_events",
    label: "Normal",
    icon: FiCheckCircle,
    color: "text-green-400",
    bg: "bg-green-900/20",
  },
  {
    key: "accuracy",
    label: "Accuracy",
    icon: FiPercent,
    color: "text-purple-400",
    bg: "bg-purple-900/20",
    suffix: "%",
  },
];

export default function SummaryCards({ stats }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {cards.map((card) => {
        const Icon = card.icon;
        const value = stats?.[card.key] ?? "—";
        return (
          <div
            key={card.key}
            className="bg-dark-800 rounded-xl p-5 border border-dark-700 hover:border-primary/30 transition-colors"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-sm text-gray-400">{card.label}</span>
              <div className={`p-2 rounded-lg ${card.bg}`}>
                <Icon className={`text-lg ${card.color}`} />
              </div>
            </div>
            <p className="text-2xl font-bold text-white">
              {value}
              {card.suffix || ""}
            </p>
            {card.key === "anomalies_detected" && stats?.total_events > 0 && (
              <p className="text-xs text-gray-500 mt-1">
                {((stats.anomalies_detected / stats.total_events) * 100).toFixed(1)}% of
                total
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
