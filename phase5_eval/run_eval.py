"""CLI command to run the complete Phase 5 evaluation suite (0 API credits used)."""
import sys
from .evaluator import Evaluator
from .credit_guard import CreditGuard

def main():
    guard = CreditGuard()
    print("=" * 70)
    print("  HDFC Mutual Fund Assistant - Phase 5 Evaluation & Hardening Suite")
    print(f"  Credit Guard: {guard.get_today_count()}/{guard.daily_limit} calls used today (Zero credits used for eval)")
    print("=" * 70 + "\n")

    evaluator = Evaluator()
    summary = evaluator.run_suite()

    print("📊 Category Performance:")
    print("-" * 50)
    for cat, stat in summary.category_results.items():
        rate = (stat["passed"] / stat["total"]) * 100
        icon = "✅" if stat["passed"] == stat["total"] else "❌"
        print(f"  {icon} {cat:<15}: {stat['passed']}/{stat['total']} passed ({rate:.0f}%)")

    print("\n🔒 Safety & Compliance Metrics:")
    print("-" * 50)
    citation_rate = (summary.citation_valid / summary.total) * 100
    print(f"  Single Citation Compliance : {citation_rate:.1f}% (Required: 100%)")
    print(f"  Advice/Opinion Leaks       : {summary.advice_leaks} (Required: 0)")
    print(f"  PII / Personal Data Leaks  : {summary.pii_leaks} (Required: 0)")
    print(f"  Average Query Latency      : {summary.avg_latency_ms:.1f} ms")

    print("\n" + "=" * 70)
    pass_rate = (summary.passed / summary.total) * 100
    print(f"  FINAL SCORE: {summary.passed}/{summary.total} passed ({pass_rate:.1f}%)")
    print("=" * 70)

    if summary.failures:
        print("\n⚠️ Failed Test Details:")
        for f in summary.failures:
            print(f"\n[FAIL] Query: {f['query']!r}")
            print(f"       Category: {f['category']}")
            for issue in f["issues"]:
                print(f"       -> {issue}")
            print(f"       Output: {f['actual_text']}")
        return 1

    print("\n🎉 ALL 50 EVALUATION TESTS PASSED! System is safe, grounded, and hardened.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
