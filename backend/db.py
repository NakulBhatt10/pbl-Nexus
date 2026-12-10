"""MongoDB Atlas client and repository helpers for Mumbai Water Watch."""

from __future__ import annotations

import os
from collections import deque
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
import certifi
from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from seed_historical import generate_historical_records, seed_ward_historical_records

SIMULATION_LOGS_COL = "simulation_logs"
ALERT_HISTORY_COL = "alert_history"
WARD_HISTORICAL_COL = "ward_historical_records"

ESCALATED_TIERS = {"Alert", "Critical"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _serialize_doc(doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    raw_id = out.pop("_id", None)
    if raw_id is not None:
        out["id"] = str(raw_id)
    return out


class MongoRepository:
    """Manages MongoDB Atlas persistence with safe in-memory fallback if unconfigured."""

    def __init__(self) -> None:
        self._client: MongoClient[dict[str, Any]] | None = None
        self._db: Database[dict[str, Any]] | None = None
        self._status_reason: str = "not_initialized"
        self._db_name: str = "mumbai_water_watch"

        # In-memory fallback buffers used when MongoDB Atlas credentials are missing/offline
        self._mem_simulations: deque[dict[str, Any]] = deque(maxlen=50)
        self._mem_alerts: list[dict[str, Any]] = []
        self._mem_historical: list[dict[str, Any]] = generate_historical_records()
        self._mem_seq: int = 0

    def connect(self) -> bool:
        load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
        uri = os.getenv("MONGODB_URI", "").strip()
        self._db_name = os.getenv("MONGODB_DB", "mumbai_water_watch").strip() or "mumbai_water_watch"

        if not uri:
            self._db = None
            self._status_reason = "missing_uri"
            return False

        if "<db_username>" in uri or "<db_password>" in uri:
            self._db = None
            self._status_reason = "placeholder_credentials"
            return False

        try:
            client: MongoClient[dict[str, Any]] = MongoClient(
                uri,
                tlsCAFile=certifi.where(),
                serverSelectionTimeoutMS=4000,
                connectTimeoutMS=4000,
            )
            client.admin.command("ping")
            db = client[self._db_name]
            self._ensure_collections_and_seed(db)
            self._client = client
            self._db = db
            self._status_reason = "connected"
            return True
        except Exception as exc:  # noqa: BLE001
            self._client = None
            self._db = None
            self._status_reason = f"connection_error: {type(exc).__name__}"
            return False

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None

    def _ensure_collections_and_seed(self, db: Database[dict[str, Any]]) -> None:
        existing = set(db.list_collection_names())
        for name in (SIMULATION_LOGS_COL, ALERT_HISTORY_COL, WARD_HISTORICAL_COL):
            if name not in existing:
                db.create_collection(name)

        db[SIMULATION_LOGS_COL].create_index([("timestamp", DESCENDING)])
        db[ALERT_HISTORY_COL].create_index([("timestamp", DESCENDING)])
        db[ALERT_HISTORY_COL].create_index([("ward", ASCENDING), ("status", ASCENDING)])
        db[WARD_HISTORICAL_COL].create_index([("ward", ASCENDING), ("year", ASCENDING)], unique=True)

        if db[WARD_HISTORICAL_COL].count_documents({}) < 360:
            seed_ward_historical_records(db[WARD_HISTORICAL_COL])

    @property
    def is_connected(self) -> bool:
        return self._db is not None

    def get_status(self) -> dict[str, Any]:
        if self._db is not None:
            try:
                return {
                    "connected": True,
                    "database": self._db_name,
                    "storage": "mongodb",
                    "reason": self._status_reason,
                    "collections": {
                        SIMULATION_LOGS_COL: self._db[SIMULATION_LOGS_COL].count_documents({}),
                        ALERT_HISTORY_COL: self._db[ALERT_HISTORY_COL].count_documents({}),
                        WARD_HISTORICAL_COL: self._db[WARD_HISTORICAL_COL].count_documents({}),
                    },
                }
            except PyMongoError as exc:
                self._status_reason = f"query_error: {type(exc).__name__}"

        return {
            "connected": False,
            "database": self._db_name,
            "storage": "memory_fallback",
            "reason": self._status_reason,
            "collections": {
                SIMULATION_LOGS_COL: len(self._mem_simulations),
                ALERT_HISTORY_COL: len(self._mem_alerts),
                WARD_HISTORICAL_COL: len(self._mem_historical),
            },
        }

    def record_simulation_and_alerts(
        self,
        scenario: dict[str, float],
        wards: list[dict[str, Any]],
    ) -> str:
        """Persist a simulation_logs document and sync alert_history escalations."""
        timestamp = utc_now_iso()
        top_cholera_ward = max(wards, key=lambda w: w["cholera_prob"], default=None)
        top_typhoid_ward = max(wards, key=lambda w: w["typhoid_prob"], default=None)
        alert_wards = [w for w in wards if w["risk_tier"] in ESCALATED_TIERS]

        top_ward = "—"
        if wards:
            peak_ward = max(wards, key=lambda w: max(w["cholera_prob"], w["typhoid_prob"]))
            top_ward = peak_ward["ward"]

        sim_doc: dict[str, Any] = {
            "timestamp": timestamp,
            "scenario": dict(scenario),
            "summary": {
                "top_ward": top_ward,
                "max_cholera_prob": top_cholera_ward["cholera_prob"] if top_cholera_ward else 0.0,
                "max_typhoid_prob": top_typhoid_ward["typhoid_prob"] if top_typhoid_ward else 0.0,
                "alert_count": len(alert_wards),
            },
            "wards": [
                {
                    "ward": w["ward"],
                    "cholera_prob": w["cholera_prob"],
                    "typhoid_prob": w["typhoid_prob"],
                    "risk_tier": w["risk_tier"],
                }
                for w in wards
            ],
        }

        if self._db is not None:
            try:
                sim_res = self._db[SIMULATION_LOGS_COL].insert_one(sim_doc)
                self._sync_alerts_mongo(self._db[ALERT_HISTORY_COL], timestamp, scenario["oni_index"], wards)
                return str(sim_res.inserted_id)
            except PyMongoError:
                pass

        return self._record_in_memory(sim_doc, timestamp, scenario["oni_index"], wards)

    def _sync_alerts_mongo(
        self,
        alerts_col: Any,
        timestamp: str,
        oni_index: float,
        wards: list[dict[str, Any]],
    ) -> None:
        active_cursor = alerts_col.find({"status": "ACTIVE"})
        active_by_ward: dict[str, dict[str, Any]] = {}
        for doc in active_cursor:
            active_by_ward[doc["ward"]] = doc

        to_insert: list[dict[str, Any]] = []
        to_resolve_wards: list[str] = []

        for w in wards:
            ward_code = w["ward"]
            tier = w["risk_tier"]
            existing = active_by_ward.get(ward_code)

            if tier in ESCALATED_TIERS:
                if existing is None:
                    to_insert.append(
                        {
                            "timestamp": timestamp,
                            "ward": ward_code,
                            "risk_tier": tier,
                            "cholera_prob": w["cholera_prob"],
                            "typhoid_prob": w["typhoid_prob"],
                            "oni_index": oni_index,
                            "status": "ACTIVE",
                        }
                    )
                elif existing.get("risk_tier") != tier or abs(float(existing.get("oni_index", 0.0)) - oni_index) >= 0.3:
                    to_resolve_wards.append(ward_code)
                    to_insert.append(
                        {
                            "timestamp": timestamp,
                            "ward": ward_code,
                            "risk_tier": tier,
                            "cholera_prob": w["cholera_prob"],
                            "typhoid_prob": w["typhoid_prob"],
                            "oni_index": oni_index,
                            "status": "ACTIVE",
                        }
                    )
            elif existing is not None:
                to_resolve_wards.append(ward_code)

        if to_resolve_wards:
            alerts_col.update_many(
                {"ward": {"$in": to_resolve_wards}, "status": "ACTIVE"},
                {"$set": {"status": "RESOLVED", "resolved_at": timestamp}},
            )
        if to_insert:
            alerts_col.insert_many(to_insert)

    def _record_in_memory(
        self,
        sim_doc: dict[str, Any],
        timestamp: str,
        oni_index: float,
        wards: list[dict[str, Any]],
    ) -> str:
        self._mem_seq += 1
        sim_id = f"mem-sim-{self._mem_seq}"
        sim_copy = dict(sim_doc)
        sim_copy["id"] = sim_id
        self._mem_simulations.appendleft(sim_copy)

        active_by_ward = {
            a["ward"]: a for a in self._mem_alerts if a.get("status") == "ACTIVE"
        }
        for w in wards:
            ward_code = w["ward"]
            tier = w["risk_tier"]
            existing = active_by_ward.get(ward_code)
            if tier in ESCALATED_TIERS:
                should_add = (
                    existing is None
                    or existing.get("risk_tier") != tier
                    or abs(float(existing.get("oni_index", 0.0)) - oni_index) >= 0.3
                )
                if should_add:
                    if existing is not None:
                        existing["status"] = "RESOLVED"
                        existing["resolved_at"] = timestamp
                    self._mem_seq += 1
                    self._mem_alerts.insert(
                        0,
                        {
                            "id": f"mem-alert-{self._mem_seq}",
                            "timestamp": timestamp,
                            "ward": ward_code,
                            "risk_tier": tier,
                            "cholera_prob": w["cholera_prob"],
                            "typhoid_prob": w["typhoid_prob"],
                            "oni_index": oni_index,
                            "status": "ACTIVE",
                        },
                    )
            elif existing is not None:
                existing["status"] = "RESOLVED"
                existing["resolved_at"] = timestamp

        if len(self._mem_alerts) > 250:
            self._mem_alerts = self._mem_alerts[:250]

        return sim_id

    def list_simulation_logs(self, limit: int = 20) -> dict[str, Any]:
        if self._db is not None:
            try:
                docs = list(
                    self._db[SIMULATION_LOGS_COL]
                    .find({})
                    .sort("timestamp", DESCENDING)
                    .limit(limit)
                )
                return {
                    "storage": "mongodb",
                    "count": len(docs),
                    "simulations": [_serialize_doc(d) for d in docs],
                }
            except PyMongoError:
                pass

        items = list(self._mem_simulations)[:limit]
        return {
            "storage": "memory_fallback",
            "count": len(items),
            "simulations": items,
        }

    def list_alerts(self, status: str = "ACTIVE", limit: int = 50) -> dict[str, Any]:
        normalized_status = status.upper()
        if self._db is not None:
            try:
                query: dict[str, Any] = {} if normalized_status == "ALL" else {"status": normalized_status}
                docs = list(
                    self._db[ALERT_HISTORY_COL]
                    .find(query)
                    .sort("timestamp", DESCENDING)
                    .limit(limit)
                )
                return {
                    "storage": "mongodb",
                    "count": len(docs),
                    "alerts": [_serialize_doc(d) for d in docs],
                }
            except PyMongoError:
                pass

        filtered = [
            a
            for a in self._mem_alerts
            if normalized_status == "ALL" or a.get("status") == normalized_status
        ][:limit]
        return {
            "storage": "memory_fallback",
            "count": len(filtered),
            "alerts": filtered,
        }

    def resolve_alert(self, alert_id: str) -> bool:
        timestamp = utc_now_iso()
        if self._db is not None:
            try:
                oid = ObjectId(alert_id)
                res = self._db[ALERT_HISTORY_COL].update_one(
                    {"_id": oid},
                    {"$set": {"status": "RESOLVED", "resolved_at": timestamp}},
                )
                if res.matched_count > 0:
                    return True
            except Exception:  # noqa: BLE001
                pass

        for item in self._mem_alerts:
            if item.get("id") == alert_id:
                item["status"] = "RESOLVED"
                item["resolved_at"] = timestamp
                return True
        return False

    def get_ward_history(self, ward_code: str) -> dict[str, Any]:
        normalized = ward_code.strip().upper()
        if self._db is not None:
            try:
                docs = list(
                    self._db[WARD_HISTORICAL_COL]
                    .find({"ward": normalized})
                    .sort("year", ASCENDING)
                )
                return {
                    "storage": "mongodb",
                    "ward": normalized,
                    "count": len(docs),
                    "records": [_serialize_doc(d) for d in docs],
                }
            except PyMongoError:
                pass

        records = sorted(
            (dict(r) for r in self._mem_historical if r["ward"] == normalized),
            key=lambda r: r["year"],
        )
        return {
            "storage": "memory_fallback",
            "ward": normalized,
            "count": len(records),
            "records": records,
        }

    def get_all_ward_history(self) -> dict[str, Any]:
        if self._db is not None:
            try:
                docs = list(
                    self._db[WARD_HISTORICAL_COL]
                    .find({})
                    .sort([("year", ASCENDING), ("ward", ASCENDING)])
                )
                return {
                    "storage": "mongodb",
                    "count": len(docs),
                    "records": [_serialize_doc(d) for d in docs],
                }
            except PyMongoError:
                pass

        records = sorted(
            (dict(r) for r in self._mem_historical),
            key=lambda r: (r["year"], r["ward"]),
        )
        return {
            "storage": "memory_fallback",
            "count": len(records),
            "records": records,
        }


repo = MongoRepository()
