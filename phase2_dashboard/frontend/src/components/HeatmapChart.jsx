import React from "react";

export default function HeatmapChart({ cameraStats }) {
  // cameraStats = [{ _id: "cam_01", count: 50, anomalies: 12 }, ...]
  const stats = cameraStats || [];

  const maxAnomalies = Math.max(1, ...stats.map((s) => s.anomalies || 0));

  const getColor = (anomalies) => {
    const ratio = anomalies / maxAnomalies;
    if (ratio > 0.7) return "bg-red-600";
    if (ratio > 0.4) return "bg-orange-500";
    if (ratio > 0.1) return "bg-yellow-500";
    return "bg-green-600";
  };

  return (
    <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
      <h3 className="text-sm font-semibold text-gray-300 mb-4">
        Camera-wise Anomaly Heatmap
      </h3>
      {stats.length === 0 ? (
        <p className="text-gray-500 text-sm text-center py-8">No camera data yet</p>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
          {stats.map((cam) => (
            <div
              key={cam._id}
              className={`rounded-lg p-4 text-center ${getColor(
                cam.anomalies || 0
              )} bg-opacity-20 border border-dark-600`}
            >
              <p className="text-xs text-gray-400 mb-1">{cam._id || "Unknown"}</p>
              <p className="text-xl font-bold text-white">{cam.anomalies || 0}</p>
              <p className="text-xs text-gray-400">
                / {cam.count || 0} events
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Legend */}
      <div className="flex items-center gap-4 mt-4 text-xs text-gray-400">
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded bg-green-600" /> Low
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded bg-yellow-500" /> Medium
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded bg-orange-500" /> High
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-3 rounded bg-red-600" /> Critical
        </span>
      </div>
    </div>
  );
}
