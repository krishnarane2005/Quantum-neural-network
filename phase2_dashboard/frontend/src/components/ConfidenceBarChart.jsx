import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

export default function ConfidenceBarChart({ events }) {
  // Bucket confidence into ranges
  const buckets = {
    "50-60%": 0,
    "60-70%": 0,
    "70-80%": 0,
    "80-90%": 0,
    "90-100%": 0,
  };

  (events || []).forEach((e) => {
    const c = e.confidence || 0;
    if (c >= 90) buckets["90-100%"]++;
    else if (c >= 80) buckets["80-90%"]++;
    else if (c >= 70) buckets["70-80%"]++;
    else if (c >= 60) buckets["60-70%"]++;
    else buckets["50-60%"]++;
  });

  const data = Object.entries(buckets).map(([range, count]) => ({
    range,
    count,
  }));

  return (
    <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
      <h3 className="text-sm font-semibold text-gray-300 mb-4">
        Confidence Distribution
      </h3>
      {events?.length === 0 ? (
        <p className="text-gray-500 text-sm text-center py-8">No data yet</p>
      ) : (
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis
              dataKey="range"
              tick={{ fill: "#94a3b8", fontSize: 11 }}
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
            <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
