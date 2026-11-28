"""Unit tests for Phase 3 RAG fallback (cache, retriever, citation validation, pipeline)."""
import sys
from phase1_ingestion import config as p1
from phase2_router import config as p2
from .cache import RAGCache
from .retriever import Retriever
from .pipeline import RAGPipeline
from . import config

def test_retriever():
    retriever = Retriever()
    # Test query targeting ELSS
    res = retriever.retrieve("What is the lock in duration for ELSS funds?", top_k=2)
    assert len(res) == 2
    assert "hdfc-elss-tax-saver" in res[0]["id"]
    assert res[0]["score"] > 0.40

    # Test query targeting statement download
    res_statement = retriever.retrieve("How can I get capital gains statement?", top_k=2)
    assert "statement-download" in res_statement[0]["id"]
    assert res_statement[0]["source_url"] == p1.STATEMENT_PAGE_URL
    print("Retriever tests passed.")

def test_cache(tmp_path):
    cache = RAGCache(cache_path=tmp_path / "test_cache.json")
    cache.set("What is lock in?", "3 years", p1.SCHEMES[3]["url"])
    hit = cache.get("  what is lock in?  ")
    assert hit is not None
    assert hit["answer_text"] == "3 years"
    assert hit["source_url"] == p1.SCHEMES[3]["url"]
    print("Cache tests passed.")

def test_pipeline_without_llm():
    # Pipeline without API key should safely answer template questions, refuse advice, and use retrieval for free-form
    pipeline = RAGPipeline(groq_key=None)

    # 1. Template fact question (Phase 2 intercept)
    r1 = pipeline.answer("Expense ratio of HDFC Large Cap Fund?")
    assert r1.kind == "fact"
    assert "0.98%" in r1.text
    assert r1.source_url == p1.SCHEMES[2]["url"]

    # 2. Advice question (Phase 2 intercept -> refusal)
    r2 = pipeline.answer("Should I invest in HDFC ELSS?")
    assert r2.kind == "refusal"
    assert r2.source_url == p2.EDUCATION_URL

    # 3. Freeform query handled via retrieval fallback
    r3 = pipeline.answer("When was HDFC mutual fund established and what is its history?")
    assert r3.kind in ("rag_retrieval_only", "rag_cached")
    assert r3.source_url in p2.ALLOWED_CITATIONS
    assert not r3.needs_llm

    print("Pipeline integration tests passed.")

def run_all():
    from pathlib import Path
    import tempfile
    test_retriever()
    with tempfile.TemporaryDirectory() as tmp:
        test_cache(Path(tmp))
    test_pipeline_without_llm()
    print("\nAll Phase 3 RAG tests passed successfully!")

if __name__ == "__main__":
    run_all()
