import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 120000,   // video uploads may be large
  headers: { "Content-Type": "application/json" },
});

// ── Endpoints ──

/** Upload a video file for QNN analysis (drag & drop) */
export const uploadVideo = (file, cameraId = "upload", onProgress) => {
  const form = new FormData();
  form.append("file", file);
  form.append("camera_id", cameraId);

  return api.post("/predict/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 300000,   // 5 min for large videos
    onUploadProgress: onProgress
      ? (e) => onProgress(Math.round((e.loaded * 100) / (e.total || 1)))
      : undefined,
  });
};

export const predictFrame = (videoFrame, cameraId = "cam_01") =>
  api.post("/predict", { video_frame: videoFrame, camera_id: cameraId });

export const predictVideo = (videoPath, cameraId = "cam_01") =>
  api.post("/predict/video", { video_path: videoPath, camera_id: cameraId });

export const predictFolder = (folderPath, cameraId = "cam_01") =>
  api.post("/predict/folder", { folder_path: folderPath, camera_id: cameraId });

export const getLogs = (params = {}) => api.get("/logs", { params });

export const getStats = () => api.get("/stats");

export const getTrend = (hours = 24) => api.get("/trend", { params: { hours } });

export const getHealth = () => api.get("/health");

export default api;
