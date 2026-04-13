"""
data_pipeline.py — Stitch AI Workflow Simulation
Simulates a multi-step data pipeline for:
  1. Expense Processing Workflow
  2. Prediction Pipeline Workflow
  3. AI Advisory Workflow
  4. Anomaly Detection Workflow

In production, replace these with actual Stitch AI (or Apache Airflow / Prefect) DAG triggers.
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("data_pipeline")


# ─── Pipeline Step Result ────────────────────────────────────────────────────
@dataclass
class StepResult:
    step_name: str
    status: str          # "success" | "failed" | "skipped"
    output: dict
    duration_ms: float
    error: Optional[str] = None


@dataclass
class PipelineResult:
    pipeline_name: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    steps: List[StepResult] = field(default_factory=list)
    final_output: dict = field(default_factory=dict)
    status: str = "running"

    def add_step(self, result: StepResult):
        self.steps.append(result)
        if result.status == "failed":
            self.status = "failed"

    def complete(self, output: dict):
        self.completed_at = datetime.utcnow()
        self.final_output = output
        if self.status != "failed":
            self.status = "success"

    def to_dict(self) -> dict:
        duration = None
        if self.completed_at:
            duration = (self.completed_at - self.started_at).total_seconds()
        return {
            "pipeline":     self.pipeline_name,
            "status":       self.status,
            "started_at":   self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_sec": round(duration, 3) if duration else None,
            "steps":        [
                {
                    "step":        s.step_name,
                    "status":      s.status,
                    "duration_ms": round(s.duration_ms, 1),
                    "output":      s.output,
                    "error":       s.error,
                }
                for s in self.steps
            ],
            "output": self.final_output,
        }


# ─── Helper: timed step ─────────────────────────────────────────────────────
async def _run_step(name: str, coro) -> StepResult:
    t0 = asyncio.get_event_loop().time()
    try:
        output = await coro
        duration = (asyncio.get_event_loop().time() - t0) * 1000
        logger.info(f"  ✅ [{name}] completed in {duration:.1f}ms")
        return StepResult(step_name=name, status="success", output=output, duration_ms=duration)
    except Exception as e:
        duration = (asyncio.get_event_loop().time() - t0) * 1000
        logger.error(f"  ❌ [{name}] failed: {e}")
        return StepResult(step_name=name, status="failed", output={}, duration_ms=duration, error=str(e))


# ════════════════════════════════════════════════════════════════════════════
# WORKFLOW 1 — Expense Processing Pipeline
# ════════════════════════════════════════════════════════════════════════════
async def run_expense_pipeline(raw_transactions: List[dict]) -> PipelineResult:
    """
    Stitch AI Workflow 1: Expense Processing
    
    Steps:
      1. clean_and_normalize   — strip nulls, standardise date/amount formats
      2. auto_categorize       — NLP keyword categorization
      3. store_structured      — persist to database (simulated)
      4. trigger_analytics     — fire downstream analytics refresh
    """
    pipeline = PipelineResult(
        pipeline_name="expense_processing",
        started_at=datetime.utcnow()
    )
    logger.info(f"🚀 Starting expense_processing pipeline ({len(raw_transactions)} transactions)")

    # ── Step 1: Clean & Normalize ──────────────────────────────────────────
    async def _clean(txns):
        from models.ml.categorizer import auto_categorize
        import re
        cleaned = []
        skipped = 0
        for t in txns:
            amt = t.get("amount")
            if amt is None or float(amt) <= 0:
                skipped += 1
                continue
            merchant = str(t.get("merchant", "Unknown")).strip()
            merchant = re.sub(r"\s+", " ", merchant)
            cleaned.append({
                **t,
                "amount":   round(float(amt), 2),
                "merchant": merchant,
                "date":     t.get("date", datetime.utcnow().isoformat()),
            })
        return {"cleaned_count": len(cleaned), "skipped": skipped, "data": cleaned}

    step1 = await _run_step("clean_and_normalize", _clean(raw_transactions))
    pipeline.add_step(step1)
    if step1.status == "failed":
        pipeline.complete({}); return pipeline
    cleaned_data = step1.output.get("data", raw_transactions)

    # ── Step 2: Auto-Categorize ────────────────────────────────────────────
    async def _categorize(txns):
        from models.ml.categorizer import auto_categorize
        cat_counts: dict = {}
        for t in txns:
            if not t.get("category") or t["category"] in ("", "Uncategorized", None):
                t["category"] = auto_categorize(
                    t.get("merchant", ""),
                    t.get("description", "")
                )
            cat_counts[t["category"]] = cat_counts.get(t["category"], 0) + 1
        return {"categorized": len(txns), "category_distribution": cat_counts}

    step2 = await _run_step("auto_categorize", _categorize(cleaned_data))
    pipeline.add_step(step2)

    # ── Step 3: Store Structured ───────────────────────────────────────────
    async def _store(txns):
        await asyncio.sleep(0.01)  # Simulate DB write latency
        return {"stored": len(txns), "table": "transactions", "timestamp": datetime.utcnow().isoformat()}

    step3 = await _run_step("store_structured", _store(cleaned_data))
    pipeline.add_step(step3)

    # ── Step 4: Trigger Analytics ──────────────────────────────────────────
    async def _trigger():
        await asyncio.sleep(0.005)
        return {"events_fired": ["analytics.refresh", "dashboard.update", "anomaly.scan_new"]}

    step4 = await _run_step("trigger_analytics", _trigger())
    pipeline.add_step(step4)

    pipeline.complete({
        "processed": len(cleaned_data),
        "skipped":   step1.output.get("skipped", 0),
        "categories": step2.output.get("category_distribution", {}),
    })
    logger.info(f"✅ expense_processing done — {len(cleaned_data)} transactions processed")
    return pipeline


# ════════════════════════════════════════════════════════════════════════════
# WORKFLOW 2 — Prediction Pipeline
# ════════════════════════════════════════════════════════════════════════════
async def run_prediction_pipeline(
    user_id: int,
    historical_transactions: List[dict]
) -> PipelineResult:
    """
    Stitch AI Workflow 2: Prediction Pipeline
    
    Steps:
      1. aggregate_monthly     — group txns into monthly buckets
      2. run_ml_model          — apply Linear Regression / time-series
      3. generate_predictions  — produce 30-day forecast per category
      4. send_to_claude        — get natural language explanation
    """
    pipeline = PipelineResult(
        pipeline_name="prediction_pipeline",
        started_at=datetime.utcnow()
    )
    logger.info(f"🔮 Starting prediction_pipeline for user {user_id}")

    # ── Step 1: Aggregate Monthly ──────────────────────────────────────────
    async def _aggregate(txns):
        from collections import defaultdict
        monthly: dict = defaultdict(float)
        for t in txns:
            if t.get("type") == "expense":
                month = t["date"][:7] if isinstance(t["date"], str) else t["date"].strftime("%Y-%m")
                monthly[t.get("category", "Other")] = monthly[t.get("category", "Other")] + t.get("amount", 0)
        return {"aggregated_categories": len(monthly), "total_historical_spend": round(sum(monthly.values()), 2)}

    step1 = await _run_step("aggregate_monthly", _aggregate(historical_transactions))
    pipeline.add_step(step1)

    # ── Step 2: Run ML Model ───────────────────────────────────────────────
    async def _ml_model(txns):
        from models.ml.predictor import predict_next_30_days
        preds = predict_next_30_days(txns)
        total = sum(p["predicted_amount"] for p in preds)
        return {"predictions": preds, "total_predicted": round(total, 2), "model": "LinearRegression"}

    step2 = await _run_step("run_ml_model", _ml_model(historical_transactions))
    pipeline.add_step(step2)
    if step2.status == "failed":
        pipeline.complete({}); return pipeline
    predictions = step2.output.get("predictions", [])

    # ── Step 3: Generate Predictions ──────────────────────────────────────
    async def _generate(preds):
        # Add confidence intervals (±15% by default)
        enriched = []
        for p in preds:
            amt = p["predicted_amount"]
            enriched.append({
                **p,
                "lower_bound": round(amt * 0.85, 2),
                "upper_bound": round(amt * 1.15, 2),
            })
        return {"enriched_predictions": len(enriched), "data": enriched}

    step3 = await _run_step("generate_predictions", _generate(predictions))
    pipeline.add_step(step3)

    # ── Step 4: Claude Explanation ─────────────────────────────────────────
    async def _claude_explain(preds, total):
        try:
            from services.claude_service import explain_prediction
            # Build historical summary
            hist = {}
            for t in historical_transactions:
                if t.get("type") == "expense":
                    hist[t.get("category","Other")] = hist.get(t.get("category","Other"), 0) + t.get("amount", 0)
            explanation = explain_prediction(hist, preds, total)
            return {"explanation": explanation, "model": "claude-sonnet-4-20250514"}
        except Exception as e:
            return {"explanation": f"ML forecast complete. Total predicted spend: ${total:,.2f}", "error": str(e)}

    total = step2.output.get("total_predicted", 0)
    step4 = await _run_step("send_to_claude", _claude_explain(predictions, total))
    pipeline.add_step(step4)

    pipeline.complete({
        "predictions":   step3.output.get("data", predictions),
        "total":         total,
        "explanation":   step4.output.get("explanation", ""),
    })
    return pipeline


# ════════════════════════════════════════════════════════════════════════════
# WORKFLOW 3 — AI Advisory System
# ════════════════════════════════════════════════════════════════════════════
async def run_advisory_pipeline(
    user_id: int,
    financial_summary: dict,
    user_query: Optional[str] = None
) -> PipelineResult:
    """
    Stitch AI Workflow 3: AI Advisory System
    
    Steps:
      1. fetch_financial_summary   — pull user's KPIs
      2. pass_to_claude            — generate personalised insights
      3. rank_suggestions          — sort by impact score
      4. format_response           — structure for frontend
    """
    pipeline = PipelineResult(
        pipeline_name="ai_advisory",
        started_at=datetime.utcnow()
    )
    logger.info(f"🧠 Starting ai_advisory pipeline for user {user_id}")

    # ── Step 1: Fetch Summary ──────────────────────────────────────────────
    async def _fetch():
        await asyncio.sleep(0.005)
        return {
            "income":          financial_summary.get("income", 0),
            "total_expense":   financial_summary.get("spent", 0),
            "savings":         financial_summary.get("savings", 0),
            "top_category":    financial_summary.get("top_category", "N/A"),
            "expense_breakdown": financial_summary.get("expense_breakdown", {}),
        }

    step1 = await _run_step("fetch_financial_summary", _fetch())
    pipeline.add_step(step1)
    summary = step1.output

    # ── Step 2: Pass to Claude ─────────────────────────────────────────────
    async def _claude_advise():
        try:
            from services.claude_service import get_financial_advice
            advice = get_financial_advice(
                income=summary.get("income", 0),
                expense_breakdown=summary.get("expense_breakdown", {}),
                savings=summary.get("savings", 0),
                goals=[],
                query=user_query
            )
            return {"raw_advice": advice, "tokens_used": len(advice.split())}
        except Exception as e:
            return {"raw_advice": "Unable to generate AI advice at this time.", "error": str(e)}

    step2 = await _run_step("pass_to_claude", _claude_advise())
    pipeline.add_step(step2)
    raw_advice = step2.output.get("raw_advice", "")

    # ── Step 3: Rank Suggestions ───────────────────────────────────────────
    async def _rank():
        # Simple heuristic: lines starting with numbers or bullets are suggestions
        lines = [l.strip() for l in raw_advice.split("\n") if l.strip()]
        suggestions = [l for l in lines if l and l[0] in "123456789•-*"]
        return {"suggestions": suggestions[:5], "total_points": len(suggestions)}

    step3 = await _run_step("rank_suggestions", _rank())
    pipeline.add_step(step3)

    # ── Step 4: Format Response ────────────────────────────────────────────
    async def _format():
        savings_rate = (summary["savings"] / summary["income"] * 100) if summary.get("income", 0) > 0 else 0
        health_score = min(100, round(savings_rate * 2, 1))
        return {
            "health_score":   health_score,
            "savings_rate":   round(savings_rate, 1),
            "formatted_at":   datetime.utcnow().isoformat(),
        }

    step4 = await _run_step("format_response", _format())
    pipeline.add_step(step4)

    pipeline.complete({
        "advice":        raw_advice,
        "suggestions":   step3.output.get("suggestions", []),
        "health_score":  step4.output.get("health_score", 0),
        "savings_rate":  step4.output.get("savings_rate", 0),
    })
    return pipeline


# ════════════════════════════════════════════════════════════════════════════
# WORKFLOW 4 — Anomaly Detection
# ════════════════════════════════════════════════════════════════════════════
async def run_anomaly_pipeline(
    transaction: dict,
    historical_transactions: List[dict]
) -> PipelineResult:
    """
    Stitch AI Workflow 4: Anomaly Detection
    
    Steps:
      1. compare_patterns      — z-score vs historical baseline
      2. run_isolation_forest  — ML anomaly score
      3. check_alert_rules     — location, amount thresholds
      4. claude_explanation    — natural language explanation if anomaly
    """
    pipeline = PipelineResult(
        pipeline_name="anomaly_detection",
        started_at=datetime.utcnow()
    )
    logger.info(f"🔍 Starting anomaly_detection for txn: {transaction.get('merchant')} ${transaction.get('amount')}")

    # ── Step 1: Compare Patterns ───────────────────────────────────────────
    async def _compare():
        cat = transaction.get("category", "Other")
        cat_txns = [t for t in historical_transactions if t.get("category") == cat and t.get("type") == "expense"]
        if not cat_txns:
            return {"z_score": 0, "cat_mean": transaction.get("amount", 0), "cat_std": 0, "sample_size": 0}
        amounts = [t["amount"] for t in cat_txns]
        mean = sum(amounts) / len(amounts)
        variance = sum((a - mean) ** 2 for a in amounts) / len(amounts)
        std = variance ** 0.5 or 1
        z = abs(transaction.get("amount", 0) - mean) / std
        return {"z_score": round(z, 2), "cat_mean": round(mean, 2), "cat_std": round(std, 2), "sample_size": len(cat_txns)}

    step1 = await _run_step("compare_patterns", _compare())
    pipeline.add_step(step1)

    # ── Step 2: Isolation Forest ───────────────────────────────────────────
    async def _ml_score():
        from models.ml.anomaly_detector import detect_anomaly
        risk_score, is_anomaly, severity = detect_anomaly(transaction, historical_transactions)
        return {"risk_score": risk_score, "is_anomaly": is_anomaly, "severity": severity}

    step2 = await _run_step("run_isolation_forest", _ml_score())
    pipeline.add_step(step2)
    is_anomaly = step2.output.get("is_anomaly", False)
    risk_score = step2.output.get("risk_score", 0)
    severity   = step2.output.get("severity", "low")

    # ── Step 3: Alert Rules ────────────────────────────────────────────────
    async def _alert_rules():
        rules_triggered = []
        amount = transaction.get("amount", 0)
        location = str(transaction.get("location", "")).lower()
        z = step1.output.get("z_score", 0)
        if z > 3:
            rules_triggered.append(f"z_score_exceeded ({z:.1f}σ)")
        if amount > 5000:
            rules_triggered.append("high_absolute_amount")
        suspicious = ["nigeria", "unknown", "anonymous", "tor"]
        if any(s in location for s in suspicious):
            rules_triggered.append("suspicious_location")
        return {"rules_triggered": rules_triggered, "rule_count": len(rules_triggered)}

    step3 = await _run_step("check_alert_rules", _alert_rules())
    pipeline.add_step(step3)

    # ── Step 4: Claude Explanation (only if anomaly) ───────────────────────
    async def _explain():
        if not is_anomaly:
            return {"explanation": None, "skipped": True}
        try:
            from services.claude_service import explain_anomaly
            cat = transaction.get("category", "Other")
            cat_txns = [t for t in historical_transactions if t.get("category") == cat]
            avg = sum(t["amount"] for t in cat_txns) / len(cat_txns) if cat_txns else transaction.get("amount", 0)
            explanation = explain_anomaly(
                transaction=transaction,
                avg_amount=avg,
                user_history_summary=f"{len(historical_transactions)} transactions analyzed",
                risk_score=risk_score
            )
            return {"explanation": explanation, "skipped": False}
        except Exception as e:
            return {"explanation": f"Anomaly detected with risk score {risk_score:.0f}/100.", "error": str(e)}

    step4 = await _run_step("claude_explanation", _explain())
    pipeline.add_step(step4)

    pipeline.complete({
        "is_anomaly":       is_anomaly,
        "risk_score":       risk_score,
        "severity":         severity,
        "z_score":          step1.output.get("z_score", 0),
        "rules_triggered":  step3.output.get("rules_triggered", []),
        "ai_explanation":   step4.output.get("explanation"),
    })
    return pipeline


# ─── Convenience wrapper: run sync in FastAPI ─────────────────────────────
def run_pipeline_sync(coro):
    """Run an async pipeline from a synchronous context."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)