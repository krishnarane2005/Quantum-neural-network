import requests

# Test NORMAL video upload
print("=== Testing NORMAL video ===")
with open("test_normal.mp4", "rb") as f:
    resp = requests.post(
        "http://localhost:8000/predict/upload",
        files={"file": ("test_normal.mp4", f, "video/mp4")},
        data={"camera_id": "test"},
    )
print(f"Status: {resp.status_code}")
d = resp.json()
print(f"Prediction: {d.get('prediction')} | Score: {d.get('anomaly_score')} | Confidence: {d.get('confidence')}")
print(f"P(Abnormal): {d.get('probability_abnormal')} | P(Normal): {d.get('probability_normal')}")

print()

# Test ABNORMAL video upload
print("=== Testing ABNORMAL video ===")
with open("test_abnormal.mp4", "rb") as f:
    resp2 = requests.post(
        "http://localhost:8000/predict/upload",
        files={"file": ("test_abnormal.mp4", f, "video/mp4")},
        data={"camera_id": "test"},
    )
print(f"Status: {resp2.status_code}")
d2 = resp2.json()
print(f"Prediction: {d2.get('prediction')} | Score: {d2.get('anomaly_score')} | Confidence: {d2.get('confidence')}")
print(f"P(Abnormal): {d2.get('probability_abnormal')} | P(Normal): {d2.get('probability_normal')}")
