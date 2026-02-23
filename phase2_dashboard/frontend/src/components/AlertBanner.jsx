import React from "react";
import { FiAlertTriangle, FiX } from "react-icons/fi";

export default function AlertBanner({ event, onDismiss }) {
  if (!event || event.prediction !== "Anomalous") return null;

  return (
    <div className="bg-red-900/20 border border-red-800 rounded-xl p-4 flex items-center justify-between animate-pulse">
      <div className="flex items-center gap-3">
        <FiAlertTriangle className="text-red-400 text-xl" />
        <div>
          <p className="text-sm font-semibold text-red-300">
            Anomaly Detected!
          </p>
          <p className="text-xs text-red-400">
            Camera {event.camera_id} — Score: {event.anomaly_score?.toFixed(3)} —
            Confidence: {event.confidence?.toFixed(1)}%
          </p>
        </div>
      </div>
      <button
        onClick={onDismiss}
        className="p-1 rounded hover:bg-red-800/50 transition-colors"
      >
        <FiX className="text-red-400" />
      </button>
    </div>
  );
}
