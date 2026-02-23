"""
Frame Extractor utility — extract frames from video files or webcam.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional


def extract_frames_from_video(
    video_path: str,
    num_frames: int = 16,
    target_size: tuple = (224, 224),
) -> Optional[np.ndarray]:
    """Extract evenly spaced frames from a video file."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        cap.release()
        return None

    indices = np.linspace(0, total - 1, num_frames, dtype=int)
    frames = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ret, frame = cap.read()
        if ret:
            frame = cv2.resize(frame, target_size)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(frame)
    cap.release()

    if len(frames) < 2:
        return None
    return np.array(frames[:num_frames])


def extract_frames_from_folder(
    folder_path: str,
    num_frames: int = 16,
    target_size: tuple = (224, 224),
) -> Optional[np.ndarray]:
    """Extract frames from a folder of JPEG images."""
    folder = Path(folder_path)
    jpgs = sorted(folder.glob("*.jpg"))
    if not jpgs:
        return None

    indices = np.linspace(0, len(jpgs) - 1, num_frames, dtype=int)
    frames = []
    for idx in indices:
        img = cv2.imread(str(jpgs[idx]))
        if img is not None:
            img = cv2.resize(img, target_size)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            frames.append(img)

    if len(frames) < 2:
        return None
    return np.array(frames[:num_frames])
