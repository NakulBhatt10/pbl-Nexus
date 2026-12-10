from contextlib import asynccontextmanager
import os

import joblib
import numpy as np
import torch
import torch.nn as nn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from torch_geometric.nn import GCNConv

from db import repo


class MumbaiSTGNN(nn.Module):
    def __init__(self, in_features=5, hidden_dim=16, out_diseases=2):
        super().__init__()
        self.gcn = GCNConv(in_features, hidden_dim)
        self.dropout = nn.Dropout(0.3)
        self.gru = nn.GRU(hidden_dim, hidden_dim, batch_first=True)
        self.head = nn.Linear(hidden_dim, out_diseases)

    def forward(self, x_seq, edge_index, edge_weight):
        spatial_out = [
            self.dropout(torch.relu(self.gcn(x_seq[t], edge_index, edge_weight)))
            for t in range(x_seq.size(0))
        ]
        temporal_in = torch.stack(spatial_out, dim=1)
        gru_out, _ = self.gru(temporal_in)
        return self.head(self.dropout(gru_out[:, -1, :]))


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
checkpoint = torch.load(
    os.path.join(BASE_DIR, "mumbai_stgnn_weights.pt"),
    map_location="cpu",
    weights_only=False,
)
scaler = joblib.load(os.path.join(BASE_DIR, "feature_scaler.pkl"))
edge_index = checkpoint["edge_index"]
edge_weight = checkpoint["edge_weight"]
WARDS = checkpoint["wards"]

model = MumbaiSTGNN(in_features=5, hidden_dim=16, out_diseases=2)
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    repo.connect()
    yield
    repo.close()


app = FastAPI(
    title="Mumbai Water Watch STGNN API",
    version="1.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_tier(prob: float) -> str:
    if prob >= 0.75:
        return "Critical"
    if prob >= 0.50:
        return "Alert"
    if prob >= 0.25:
        return "Watch"
    return "Low"


@app.get("/api/health")
def health_check():
    db_status = repo.get_status()
    return {
        "status": "ok",
        "wards_loaded": len(WARDS),
        "mongodb": db_status,
    }


@app.get("/api/wards/risk")
def predict_ward_risk(
    oni_index: float = Query(1.8, ge=-2.0, le=2.5, description="El Nino ONI Anomaly (-2.0 to +2.5)"),
    rainfall_mm: float = Query(15.0, ge=0.0, le=1000.0, description="Monthly Rainfall in mm"),
    temp_c: float = Query(31.0, ge=10.0, le=50.0, description="Temperature in Celsius"),
    humidity: float = Query(68.0, ge=0.0, le=100.0, description="Relative Humidity %"),
    log_run: bool = Query(True, description="Persist scenario run to simulation_logs and alert_history"),
):
    num_nodes = len(WARDS)
    rng = np.random.default_rng(42)
    ward_exposure = np.linspace(0.6, 1.4, num_nodes)
    rng.shuffle(ward_exposure)

    seq = np.zeros((6, num_nodes, 5), dtype=np.float32)
    for t in range(6):
        ramp = 0.7 + 0.06 * t
        oni_t = oni_index * ramp
        precip_t = max(0.0, rainfall_mm * (1.2 - 0.05 * t))
        scarcity = max(0.0, oni_t) * (1.0 / (precip_t + 1.0)) * ward_exposure * 10.0
        seq[t, :, 0] = oni_t
        seq[t, :, 1] = temp_c
        seq[t, :, 2] = precip_t
        seq[t, :, 3] = humidity
        seq[t, :, 4] = scarcity

    seq_scaled = scaler.transform(seq.reshape(-1, 5)).reshape(6, num_nodes, 5)
    with torch.no_grad():
        logits = model(torch.tensor(seq_scaled), edge_index, edge_weight)
        probs = torch.sigmoid(logits).numpy()

    results = []
    for i, ward in enumerate(WARDS):
        cholera_p = round(float(probs[i, 0]), 3)
        typhoid_p = round(float(probs[i, 1]), 3)
        max_p = max(cholera_p, typhoid_p)
        results.append(
            {
                "ward": ward,
                "cholera_prob": cholera_p,
                "typhoid_prob": typhoid_p,
                "risk_tier": get_tier(max_p),
                "oni_index": oni_index,
            }
        )

    scenario_payload = {
        "oni_index": oni_index,
        "rainfall_mm": rainfall_mm,
        "temp_c": temp_c,
        "humidity": humidity,
    }

    if log_run:
        repo.record_simulation_and_alerts(scenario_payload, results)

    return {
        "scenario": scenario_payload,
        "wards": results,
    }


@app.get("/api/simulations")
def get_simulation_logs(limit: int = Query(20, ge=1, le=100)):
    return repo.list_simulation_logs(limit=limit)


@app.get("/api/alerts")
def get_alert_history(
    status: str = Query("ACTIVE", pattern="^(ACTIVE|RESOLVED|ALL|active|resolved|all)$"),
    limit: int = Query(50, ge=1, le=200),
):
    return repo.list_alerts(status=status, limit=limit)


@app.patch("/api/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: str):
    updated = repo.resolve_alert(alert_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Alert record not found")
    return {"status": "RESOLVED", "id": alert_id}


@app.get("/api/wards/history")
def get_ward_historical_baseline(ward: str = Query(..., description="BMC Ward code e.g. A, L, F/N")):
    result = repo.get_ward_history(ward)
    if result["count"] == 0:
        raise HTTPException(status_code=404, detail=f"No historical records found for ward '{ward}'")
    return result


@app.get("/api/history/all")
def get_all_historical_baselines():
    return repo.get_all_ward_history()


@app.get("/api/stgnn/graph")
def get_stgnn_graph_metadata():
    src_nodes = edge_index[0].tolist()
    dst_nodes = edge_index[1].tolist()
    weights = [round(float(w), 4) for w in edge_weight.tolist()]
    edges = [
        {
            "source": WARDS[s],
            "target": WARDS[t],
            "weight": w,
        }
        for s, t, w in zip(src_nodes, dst_nodes, weights)
    ]
    return {
        "architecture": {
            "type": "GCN + GRU Spatio-Temporal Graph Neural Network",
            "in_features": 5,
            "hidden_dim": 16,
            "out_diseases": 2,
            "temporal_steps": 6,
            "features": ["oni_index", "temp_c", "rainfall_mm", "humidity", "scarcity_exposure"],
            "targets": ["cholera_prob", "typhoid_prob"],
        },
        "nodes": WARDS,
        "edge_count": len(edges),
        "edges": edges,
    }



@app.get("/api/simulations")
def get_simulation_logs(limit: int = Query(20, ge=1, le=100)):
    return repo.list_simulation_logs(limit=limit)


@app.get("/api/alerts")
def get_alert_history(
    status: str = Query("ACTIVE", pattern="^(ACTIVE|RESOLVED|ALL|active|resolved|all)$"),
    limit: int = Query(50, ge=1, le=200),
):
    return repo.list_alerts(status=status, limit=limit)


@app.patch("/api/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: str):
    updated = repo.resolve_alert(alert_id)
    if not updated:
        raise HTTPException(status_code=404, detail="Alert record not found")
    return {"status": "RESOLVED", "id": alert_id}


@app.get("/api/wards/history")
def get_ward_historical_baseline(ward: str = Query(..., description="BMC Ward code e.g. A, L, F/N")):
    result = repo.get_ward_history(ward)
    if result["count"] == 0:
        raise HTTPException(status_code=404, detail=f"No historical records found for ward '{ward}'")
    return result


@app.get("/api/history/all")
def get_all_historical_baselines():
    return repo.get_all_ward_history()


@app.get("/api/stgnn/graph")
def get_stgnn_graph_metadata():
    src_nodes = edge_index[0].tolist()
    dst_nodes = edge_index[1].tolist()
    weights = [round(float(w), 4) for w in edge_weight.tolist()]
    edges = [
        {
            "source": WARDS[s],
            "target": WARDS[t],
            "weight": w,
        }
        for s, t, w in zip(src_nodes, dst_nodes, weights)
    ]
    return {
        "architecture": {
            "type": "GCN + GRU Spatio-Temporal Graph Neural Network",
            "in_features": 5,
            "hidden_dim": 16,
            "out_diseases": 2,
            "temporal_steps": 6,
            "features": ["oni_index", "temp_c", "rainfall_mm", "humidity", "scarcity_exposure"],
            "targets": ["cholera_prob", "typhoid_prob"],
        },
        "nodes": WARDS,
        "edge_count": len(edges),
        "edges": edges,
    }