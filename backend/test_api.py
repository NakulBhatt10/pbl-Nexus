from fastapi.testclient import TestClient

from main import app
from seed_historical import WARDS, generate_historical_records

client = TestClient(app)


def test_historical_seed_has_360_records():
    records = generate_historical_records()
    assert len(records) == 360
    wards_seen = {r["ward"] for r in records}
    years_seen = {r["year"] for r in records}
    assert wards_seen == set(WARDS)
    assert years_seen == set(range(2012, 2027))

    ward_l_2019 = next(r for r in records if r["ward"] == "L" and r["year"] == 2019)
    assert ward_l_2019 == {
        "ward": "L",
        "year": 2019,
        "typhoid_cases": 182,
        "diarrhoea_cases": 1410,
        "cholera_cases_est": 1.12,
        "oni_peak": 0.8,
    }


def test_health_and_risk_logging_flow():
    with TestClient(app) as test_client:
        health = test_client.get("/api/health")
        assert health.status_code == 200
        health_data = health.json()
        assert health_data["status"] == "ok"
        assert health_data["wards_loaded"] == 24

        risk_res = test_client.get(
            "/api/wards/risk?oni_index=1.8&rainfall_mm=15.0&temp_c=31.0&humidity=68.0"
        )
        assert risk_res.status_code == 200
        risk_data = risk_res.json()
        assert len(risk_data["wards"]) == 24

        sims_res = test_client.get("/api/simulations?limit=5")
        assert sims_res.status_code == 200
        sims_data = sims_res.json()
        assert sims_data["count"] >= 1
        latest_sim = sims_data["simulations"][0]
        assert latest_sim["scenario"]["oni_index"] == 1.8
        assert "summary" in latest_sim
        assert set(latest_sim["summary"].keys()) == {
            "top_ward",
            "max_cholera_prob",
            "max_typhoid_prob",
            "alert_count",
        }

        alerts_res = test_client.get("/api/alerts?status=ACTIVE&limit=50")
        assert alerts_res.status_code == 200
        alerts_data = alerts_res.json()
        assert alerts_data["count"] >= 1
        first_alert = alerts_data["alerts"][0]
        assert first_alert["status"] == "ACTIVE"
        assert first_alert["risk_tier"] in {"Alert", "Critical"}

        resolve_res = test_client.patch(f"/api/alerts/{first_alert['id']}/resolve")
        assert resolve_res.status_code == 200
        assert resolve_res.json()["status"] == "RESOLVED"


def test_ward_history_endpoint_supports_slash_wards():
    with TestClient(app) as test_client:
        for ward_code in ("L", "F/N", "R/C"):
            res = test_client.get("/api/wards/history", params={"ward": ward_code})
            assert res.status_code == 200
            payload = res.json()
            assert payload["ward"] == ward_code
            assert payload["count"] == 15
            assert [r["year"] for r in payload["records"]] == list(range(2012, 2027))

        all_res = test_client.get("/api/history/all")
        assert all_res.status_code == 200
        assert all_res.json()["count"] == 360

        graph_res = test_client.get("/api/stgnn/graph")
        assert graph_res.status_code == 200
        graph_data = graph_res.json()
        assert len(graph_data["nodes"]) == 24
        assert graph_data["edge_count"] > 0
