import React, { useState, useEffect } from "react";
import { FiSearch, FiFilter, FiDownload } from "react-icons/fi";
import { getLogs } from "../services/api";

export default function EventLogsTable() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    camera_id: "",
    label: "",
    search: "",
  });

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const params = { page, limit: 20 };
      if (filters.camera_id) params.camera_id = filters.camera_id;
      if (filters.label) params.label = filters.label;
      const res = await getLogs(params);
      setLogs(res.data.logs || []);
    } catch (err) {
      console.error("Failed to fetch logs:", err);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, filters.label, filters.camera_id]);

  const filteredLogs = logs.filter((log) => {
    if (!filters.search) return true;
    const s = filters.search.toLowerCase();
    return (
      (log.camera_id || "").toLowerCase().includes(s) ||
      (log.label || "").toLowerCase().includes(s)
    );
  });

  const handleExport = () => {
    const csv = [
      "Timestamp,Camera ID,Prediction,Confidence,Anomaly Score,Action",
      ...filteredLogs.map(
        (l) =>
          `${l.timestamp},${l.camera_id},${l.label},${l.confidence},${l.anomaly_score},${l.action_taken || ""}`
      ),
    ].join("\n");

    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `anomaly_logs_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-dark-800 rounded-xl p-5 border border-dark-700">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-gray-300">Event Logs</h3>
        <div className="flex items-center gap-2">
          {/* Search */}
          <div className="relative">
            <FiSearch className="absolute left-2.5 top-2.5 text-gray-500 text-sm" />
            <input
              type="text"
              placeholder="Search..."
              value={filters.search}
              onChange={(e) =>
                setFilters((f) => ({ ...f, search: e.target.value }))
              }
              className="bg-dark-900 border border-dark-600 rounded-lg pl-8 pr-3 py-2 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-primary w-40"
            />
          </div>

          {/* Filter by label */}
          <select
            value={filters.label}
            onChange={(e) =>
              setFilters((f) => ({ ...f, label: e.target.value }))
            }
            className="bg-dark-900 border border-dark-600 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-primary"
          >
            <option value="">All Types</option>
            <option value="Anomalous">Anomalous</option>
            <option value="Normal">Normal</option>
          </select>

          {/* Export */}
          <button
            onClick={handleExport}
            className="flex items-center gap-1 bg-primary/10 text-primary px-3 py-2 rounded-lg text-xs hover:bg-primary/20 transition-colors"
          >
            <FiDownload className="text-sm" /> Export
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-dark-600 text-gray-400">
              <th className="text-left py-3 px-2">Timestamp</th>
              <th className="text-left py-3 px-2">Camera</th>
              <th className="text-left py-3 px-2">Prediction</th>
              <th className="text-left py-3 px-2">Confidence</th>
              <th className="text-left py-3 px-2">Score</th>
              <th className="text-left py-3 px-2">Action</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} className="text-center py-8 text-gray-500">
                  Loading...
                </td>
              </tr>
            ) : filteredLogs.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-8 text-gray-500">
                  No logs found
                </td>
              </tr>
            ) : (
              filteredLogs.map((log, idx) => (
                <tr
                  key={idx}
                  className="border-b border-dark-700 hover:bg-dark-700/50 transition-colors"
                >
                  <td className="py-3 px-2 text-gray-300">
                    {new Date(log.timestamp).toLocaleString()}
                  </td>
                  <td className="py-3 px-2 text-gray-300">
                    {log.camera_id}
                  </td>
                  <td className="py-3 px-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        log.label === "Anomalous"
                          ? "bg-red-900/30 text-red-400"
                          : "bg-green-900/30 text-green-400"
                      }`}
                    >
                      {log.label}
                    </span>
                  </td>
                  <td className="py-3 px-2 text-gray-300">
                    {log.confidence?.toFixed(1)}%
                  </td>
                  <td className="py-3 px-2 text-gray-300">
                    {log.anomaly_score?.toFixed(3)}
                  </td>
                  <td className="py-3 px-2 text-gray-300">
                    {log.action_taken || "—"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between mt-4 text-xs text-gray-400">
        <span>Page {page}</span>
        <div className="flex gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1 rounded bg-dark-700 hover:bg-dark-600 disabled:opacity-30"
          >
            Previous
          </button>
          <button
            onClick={() => setPage((p) => p + 1)}
            className="px-3 py-1 rounded bg-dark-700 hover:bg-dark-600"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
