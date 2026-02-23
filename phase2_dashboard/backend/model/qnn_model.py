"""
QNN Model Definition — ported from Phase 1 notebook.

HybridQNN: 8-qubit, 5-layer variational quantum circuit
with classical post-processing (fc1 → ReLU → dropout → fc2 → sigmoid).
"""

import torch
import torch.nn as nn
import pennylane as qml
import numpy as np

# ── Quantum device (created once, reused) ──
_dev = None
_quantum_circuit = None


def _get_quantum_circuit(n_qubits: int, n_layers: int):
    """Lazily create and cache the PennyLane QNode."""
    global _dev, _quantum_circuit
    if _quantum_circuit is not None:
        return _quantum_circuit

    _dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(_dev, interface="torch")
    def quantum_circuit(inputs, weights):
        weights = weights.reshape(n_layers, n_qubits, 3)

        # Feature encoding (angle encoding via RY)
        for i in range(n_qubits):
            qml.RY(inputs[i], wires=i)

        # Variational layers with entanglement
        for layer in range(n_layers):
            for i in range(n_qubits):
                qml.Rot(
                    weights[layer, i, 0],
                    weights[layer, i, 1],
                    weights[layer, i, 2],
                    wires=i,
                )
            # CNOT cascade
            for i in range(n_qubits - 1):
                qml.CNOT(wires=[i, i + 1])
            if n_qubits > 1:
                qml.CNOT(wires=[n_qubits - 1, 0])

        return qml.expval(qml.PauliZ(0))

    _quantum_circuit = quantum_circuit
    return _quantum_circuit


class HybridQNN(nn.Module):
    """
    Hybrid Quantum-Classical Neural Network

    Architecture
    ─────────────
    1. Angle-encoded quantum circuit (PQC)
    2. Classical post-processing: Linear(1→16) → ReLU → Dropout → Linear(16→1) → Sigmoid
    """

    def __init__(self, n_qubits: int = 8, n_layers: int = 5):
        super().__init__()
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.n_weights = n_layers * n_qubits * 3

        # Quantum weights
        self.quantum_weights = nn.Parameter(
            torch.randn(self.n_weights, dtype=torch.float32) * 0.1
        )

        # Classical post-processing
        self.fc1 = nn.Linear(1, 16)
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(0.3)
        self.fc2 = nn.Linear(16, 1)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        qc = _get_quantum_circuit(self.n_qubits, self.n_layers)
        batch_size = x.shape[0]
        quantum_outputs = []

        for i in range(batch_size):
            q_out = qc(x[i], self.quantum_weights)
            quantum_outputs.append(q_out)

        quantum_out = torch.stack(quantum_outputs).reshape(-1, 1).float()
        quantum_out = (quantum_out + 1.0) / 2.0  # shift [-1,1] → [0,1]

        x = self.fc1(quantum_out)
        x = self.relu(x)
        x = self.dropout(x)
        x = self.fc2(x)
        x = self.sigmoid(x)
        return x


def load_model(model_path: str, device: torch.device | None = None) -> HybridQNN:
    """Load a trained HybridQNN from a .pth checkpoint."""
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    n_qubits = checkpoint.get("n_qubits", 8)
    n_layers = checkpoint.get("n_layers", 5)

    model = HybridQNN(n_qubits=n_qubits, n_layers=n_layers)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    return model
