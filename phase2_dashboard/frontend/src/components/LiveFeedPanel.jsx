import React from "react";
import { FiVideo, FiAlertCircle } from "react-icons/fi";

export default function LiveFeedPanel({ latestEvent, connected }) {
  const isAnomaly = latestEvent?.prediction === "Anomalous";

  return (
    <div
      className={`bg-dark-800 rounded-xl p-5 border ${
        isAnomaly ? "border-red-500 anomaly-pulse" : "border-dark-700"
      }`}
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-gray-300 flex items-center gap-2">
          <FiVideo className="text-primary" />
          Live Camera Feed
        </h3>
        <span
          className={`text-xs px-2 py-1 rounded-full ${
            connected
              ? "bg-green-900/30 text-green-400"
              : "bg-red-900/30 text-red-400"
          }`}
        >
          {connected ? "● LIVE" : "○ OFFLINE"}
        </span>
      </div>

      {/* Feed placeholder */}
      <div
        className={`relative rounded-lg overflow-hidden bg-dark-900 flex items-center justify-center h-48 ${
          isAnomaly ? "ring-2 ring-red-500" : ""
        }`}
      >
        <div className="text-center text-gray-500">
          <FiVideo className="text-4xl mx-auto mb-2" />
          <p className="text-sm">Camera feed will appear here</p>
          <p className="text-xs mt-1">Connect a camera or upload video to start</p>
        </div>

        {/* Anomaly overlay */}
        {isAnomaly && (
          <div className="absolute inset-0 bg-red-500/10 flex items-center justify-center">
            <div className="bg-red-900/80 px-4 py-2 rounded-lg flex items-center gap-2">
              <FiAlertCircle className="text-red-400" />
              <span className="text-red-300 text-sm font-medium">
                ANOMALY DETECTED — Score: {latestEvent.anomaly_score}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Latest prediction info */}
      {latestEvent && (
        <div className="mt-3 grid grid-cols-4 gap-2 text-xs">
          <div className="bg-dark-900 rounded p-2 text-center">
            <p className="text-gray-500">Camera</p>
            <p className="text-white font-medium">
              {latestEvent.camera_id || "—"}
            </p>
          </div>
          <div className="bg-dark-900 rounded p-2 text-center">
            <p className="text-gray-500">Prediction</p>
            <p
              className={`font-medium ${
                isAnomaly ? "text-red-400" : "text-green-400"
              }`}
            >
              {latestEvent.prediction}
            </p>
          </div>
          <div className="bg-dark-900 rounded p-2 text-center">
            <p className="text-gray-500">Score</p>
            <p className="text-white font-medium">
              {latestEvent.anomaly_score?.toFixed(3) || "—"}
            </p>
          </div>
          <div className="bg-dark-900 rounded p-2 text-center">
            <p className="text-gray-500">Confidence</p>
            <p className="text-white font-medium">
              {latestEvent.confidence?.toFixed(1) || "—"}%
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
