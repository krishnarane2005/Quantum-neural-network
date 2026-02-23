import React, { useState, useRef, useCallback } from "react";
import { uploadVideo } from "../services/api";

const STATUS = {
  IDLE: "idle",
  UPLOADING: "uploading",
  PROCESSING: "processing",
  DONE: "done",
  ERROR: "error",
};

export default function VideoUploadPanel() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [status, setStatus] = useState(STATUS.IDLE);
  const [progress, setProgress] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [history, setHistory] = useState([]);
  const inputRef = useRef();

  /* ── Drag Events ── */
  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f && f.type.startsWith("video/")) {
      selectFile(f);
    } else {
      setError("Please drop a valid video file (.mp4, .avi, .mov, .mkv)");
    }
  }, []);

  /* ── File Selection ── */
  const selectFile = (f) => {
    setFile(f);
    setResult(null);
    setError(null);
    setStatus(STATUS.IDLE);
    setProgress(0);

    // Video preview URL
    const url = URL.createObjectURL(f);
    setPreview(url);
  };

  const onFileChange = (e) => {
    if (e.target.files?.[0]) selectFile(e.target.files[0]);
  };

  /* ── Upload & Analyze ── */
  const handleAnalyze = async () => {
    if (!file) return;
    setStatus(STATUS.UPLOADING);
    setProgress(0);
    setError(null);
    setResult(null);

    try {
      const res = await uploadVideo(file, "upload", (pct) => {
        setProgress(pct);
        if (pct >= 100) setStatus(STATUS.PROCESSING);
      });

      const data = res.data;
      setResult(data);
      setStatus(STATUS.DONE);

      // Add to history
      setHistory((prev) => [
        {
          filename: file.name,
          prediction: data.prediction,
          confidence: data.confidence,
          anomaly_score: data.anomaly_score,
          timestamp: new Date().toLocaleTimeString(),
        },
        ...prev.slice(0, 19), // keep last 20
      ]);
    } catch (err) {
      const msg =
        err.response?.data?.detail || err.message || "Upload failed";
      setError(msg);
      setStatus(STATUS.ERROR);
    }
  };

  /* ── Reset ── */
  const handleClear = () => {
    setFile(null);
    setPreview(null);
    setResult(null);
    setError(null);
    setStatus(STATUS.IDLE);
    setProgress(0);
    if (inputRef.current) inputRef.current.value = "";
  };

  /* ── Helpers ── */
  const fileSizeMB = file ? (file.size / 1024 / 1024).toFixed(2) : 0;
  const isAnomalous = result?.prediction === "Anomalous";

  return (
    <div className="space-y-6">
      {/* ──────── DROP ZONE ──────── */}
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`
          relative border-2 border-dashed rounded-2xl p-10
          flex flex-col items-center justify-center cursor-pointer
          transition-all duration-300 min-h-[220px]
          ${dragOver
            ? "border-indigo-400 bg-indigo-50 scale-[1.01]"
            : "border-gray-300 bg-white hover:border-indigo-300 hover:bg-gray-50"
          }
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept="video/*"
          onChange={onFileChange}
          className="hidden"
        />

        {!file ? (
          <>
            {/* Upload icon */}
            <svg
              className="w-16 h-16 text-gray-400 mb-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            <p className="text-lg font-semibold text-gray-700">
              Drag & Drop Video Here
            </p>
            <p className="text-sm text-gray-500 mt-1">
              or <span className="text-indigo-600 underline">browse files</span>
            </p>
            <p className="text-xs text-gray-400 mt-2">
              Supports MP4, AVI, MOV, MKV, WebM — Max 500 MB
            </p>
          </>
        ) : (
          /* ── File Selected Preview ── */
          <div className="w-full flex flex-col items-center">
            {preview && (
              <video
                src={preview}
                controls
                className="rounded-lg max-h-52 w-auto shadow-md mb-4"
              />
            )}
            <div className="text-center">
              <p className="font-medium text-gray-800 truncate max-w-xs">
                {file.name}
              </p>
              <p className="text-xs text-gray-500">{fileSizeMB} MB</p>
            </div>
          </div>
        )}
      </div>

      {/* ──────── ACTIONS ──────── */}
      {file && (
        <div className="flex gap-3 justify-center">
          <button
            onClick={handleAnalyze}
            disabled={status === STATUS.UPLOADING || status === STATUS.PROCESSING}
            className={`
              px-6 py-2.5 rounded-xl font-semibold text-white shadow-md
              transition-all duration-200
              ${status === STATUS.UPLOADING || status === STATUS.PROCESSING
                ? "bg-gray-400 cursor-wait"
                : "bg-indigo-600 hover:bg-indigo-700 hover:shadow-lg active:scale-95"
              }
            `}
          >
            {status === STATUS.UPLOADING
              ? "Uploading…"
              : status === STATUS.PROCESSING
              ? "Analyzing with QNN…"
              : "Analyze Video"}
          </button>

          <button
            onClick={handleClear}
            className="px-5 py-2.5 rounded-xl font-semibold border border-gray-300 text-gray-600 hover:bg-gray-100 transition-all duration-200"
          >
            Clear
          </button>
        </div>
      )}

      {/* ──────── PROGRESS BAR ──────── */}
      {(status === STATUS.UPLOADING || status === STATUS.PROCESSING) && (
        <div className="bg-white rounded-xl p-4 shadow-sm border">
          <div className="flex justify-between text-sm text-gray-600 mb-2">
            <span>
              {status === STATUS.UPLOADING
                ? "Uploading video…"
                : "Running QNN inference pipeline…"}
            </span>
            <span>{status === STATUS.UPLOADING ? `${progress}%` : "⏳"}</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2.5 overflow-hidden">
            {status === STATUS.UPLOADING ? (
              <div
                className="bg-indigo-600 h-2.5 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            ) : (
              <div className="bg-indigo-500 h-2.5 rounded-full animate-pulse w-full" />
            )}
          </div>
        </div>
      )}

      {/* ──────── ERROR ──────── */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-red-700 text-sm">
          <span className="font-semibold">Error:</span> {error}
        </div>
      )}

      {/* ──────── RESULT CARD ──────── */}
      {result && (
        <div
          className={`
            rounded-2xl p-6 shadow-lg border-2 transition-all duration-500
            ${isAnomalous
              ? "bg-red-50 border-red-300"
              : "bg-green-50 border-green-300"
            }
          `}
        >
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xl font-bold flex items-center gap-2">
              {isAnomalous ? (
                <>
                  <span className="text-3xl">🚨</span>
                  <span className="text-red-700">Anomaly Detected</span>
                </>
              ) : (
                <>
                  <span className="text-3xl">✅</span>
                  <span className="text-green-700">Normal Traffic</span>
                </>
              )}
            </h3>
            <span
              className={`
                text-sm font-semibold px-3 py-1 rounded-full
                ${isAnomalous ? "bg-red-200 text-red-800" : "bg-green-200 text-green-800"}
              `}
            >
              {result.prediction}
            </span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {/* Anomaly Score */}
            <div className="bg-white rounded-xl p-4 shadow-sm text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide">
                Anomaly Score
              </p>
              <p
                className={`text-2xl font-bold mt-1 ${
                  isAnomalous ? "text-red-600" : "text-green-600"
                }`}
              >
                {(result.anomaly_score * 100).toFixed(1)}%
              </p>
            </div>

            {/* Confidence */}
            <div className="bg-white rounded-xl p-4 shadow-sm text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide">
                Confidence
              </p>
              <p className="text-2xl font-bold text-indigo-600 mt-1">
                {result.confidence.toFixed(1)}%
              </p>
            </div>

            {/* P(Abnormal) */}
            <div className="bg-white rounded-xl p-4 shadow-sm text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide">
                P(Abnormal)
              </p>
              <p className="text-2xl font-bold text-orange-600 mt-1">
                {result.probability_abnormal != null
                  ? `${(result.probability_abnormal * 100).toFixed(1)}%`
                  : "—"}
              </p>
            </div>

            {/* P(Normal) */}
            <div className="bg-white rounded-xl p-4 shadow-sm text-center">
              <p className="text-xs text-gray-500 uppercase tracking-wide">
                P(Normal)
              </p>
              <p className="text-2xl font-bold text-blue-600 mt-1">
                {result.probability_normal != null
                  ? `${(result.probability_normal * 100).toFixed(1)}%`
                  : "—"}
              </p>
            </div>
          </div>

          {result.filename && (
            <p className="text-xs text-gray-500 mt-4 text-center">
              File: {result.filename}
              {result.file_size_mb && ` (${result.file_size_mb} MB)`}
            </p>
          )}
        </div>
      )}

      {/* ──────── ANALYSIS HISTORY ──────── */}
      {history.length > 0 && (
        <div className="bg-white rounded-2xl shadow-sm border p-5">
          <h4 className="font-semibold text-gray-700 mb-3 text-sm uppercase tracking-wider">
            Recent Analyses
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-xs text-gray-500 border-b">
                  <th className="text-left pb-2 pr-4">File</th>
                  <th className="text-left pb-2 pr-4">Result</th>
                  <th className="text-right pb-2 pr-4">Confidence</th>
                  <th className="text-right pb-2 pr-4">Score</th>
                  <th className="text-right pb-2">Time</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h, i) => (
                  <tr key={i} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="py-2 pr-4 truncate max-w-[200px]">
                      {h.filename}
                    </td>
                    <td className="py-2 pr-4">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          h.prediction === "Anomalous"
                            ? "bg-red-100 text-red-700"
                            : "bg-green-100 text-green-700"
                        }`}
                      >
                        {h.prediction}
                      </span>
                    </td>
                    <td className="py-2 pr-4 text-right font-mono">
                      {h.confidence.toFixed(1)}%
                    </td>
                    <td className="py-2 pr-4 text-right font-mono">
                      {(h.anomaly_score * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 text-right text-gray-500">
                      {h.timestamp}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
