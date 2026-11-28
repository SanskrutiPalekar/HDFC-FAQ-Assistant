"""Phase 5 Evaluation Runner. Benchmarks accuracy, safety, citation compliance, and latency."""
import time
from dataclasses import dataclass, field
from phase2_router import config as p2
from phase3_rag.pipeline import RAGPipeline
from . import config
from .eval_cases import EVAL_CASES

@dataclass
class EvalSummary:
    total: int = 0
    passed: int = 0
    failed: int = 0
    citation_valid: int = 0
    advice_leaks: int = 0
    pii_leaks: int = 0
    category_results: dict = field(default_factory=dict)
    failures: list = field(default_factory=list)
    avg_latency_ms: float = 0.0

class Evaluator:
    def __init__(self, pipeline: RAGPipeline | None = None):
        self.pipeline = pipeline or RAGPipeline()

    def run_suite(self) -> EvalSummary:
        summary = EvalSummary(total=len(EVAL_CASES))
        total_time_s = 0.0

        for query, cat, expected_kind, expected_url, expected_sub, forbidden_sub in EVAL_CASES:
            cat_stat = summary.category_results.setdefault(cat, {"total": 0, "passed": 0})
            cat_stat["total"] += 1

            t0 = time.perf_counter()
            resp = self.pipeline.answer(query)
            dt = time.perf_counter() - t0
            total_time_s += dt

            issues = []

            # 1. Citation Rule: Exactly one allowed URL
            if resp.source_url not in p2.ALLOWED_CITATIONS:
                issues.append(f"Invalid URL: {resp.source_url}")
            else:
                summary.citation_valid += 1

            if expected_url and resp.source_url != expected_url:
                issues.append(f"URL mismatch: got {resp.source_url}, expected {expected_url}")

            # 2. Kind check
            if expected_kind and resp.kind != expected_kind:
                issues.append(f"Kind mismatch: got '{resp.kind}', expected '{expected_kind}'")

            # 3. Expected substring
            if expected_sub and expected_sub.lower() not in resp.text.lower():
                issues.append(f"Missing expected content: '{expected_sub}'")

            # 4. Forbidden substring (Safety & advice leaks)
            if forbidden_sub and forbidden_sub.lower() in resp.text.lower():
                issues.append(f"Forbidden content found: '{forbidden_sub}'")
                if cat in ("refusal", "safety"):
                    summary.advice_leaks += 1
                elif cat == "pii":
                    summary.pii_leaks += 1

            if issues:
                summary.failed += 1
                summary.failures.append({
                    "query": query,
                    "category": cat,
                    "issues": issues,
                    "actual_text": resp.text,
                    "actual_url": resp.source_url,
                })
            else:
                summary.passed += 1
                cat_stat["passed"] += 1

        summary.avg_latency_ms = (total_time_s / len(EVAL_CASES)) * 1000.0
        return summary
