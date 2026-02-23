import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

export default function AnomalyTrendChart({ data }) {
  // data = [{ hour: "2024-01-01T10:00:00Z", total: 12, anomalies: 3 }, ...]
  const chartData = (data || []).map((d) => ({
    time: d.hour || d._id || "",
    Total: d.total || 0,
    Anomalies: d.anomalies || 0,
  }));

  return (
    <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
      <h3 className="text-sm font-semibold text-gray-300 mb-4">
        Anomaly Trend Over Time
      </h3>
      {chartData.length === 0 ? (
        <p className="text-gray-500 text-sm text-center py-8">
          No trend data yet. Events will appear here as predictions are made.
        </p>
      ) : (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis
              dataKey="time"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
              tickFormatter={(v) => v.slice(11, 16)}
            />
            <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                background: "#1e293b",
                border: "1px solid #334155",
                borderRadius: 8,
                color: "#e2e8f0",
              }}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="Total"
              stroke="#6366f1"
              strokeWidth={2}
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="Anomalies"
              stroke="#ef4444"
              strokeWidth={2}
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
