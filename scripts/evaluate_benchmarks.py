"""Independent Benchmark & Verification Script for PlantSathi AI.

Tests the 6 benchmark questions defined in docs/evaluation.md against the actual
ChromaDB index, measures exact Recall@1, Recall@3, MRR, and end-to-end RAG response
times on the actual local Ollama models.
"""

import time
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.retrieval.retriever import retriever
from src.rag.pipeline import rag_pipeline

BENCHMARKS = [
    {
        "id": "Q1",
        "question": "What is the recommended lubricant oil for pump P-101 bearings and what is the sump capacity?",
        "expected_page": 3,
        "expected_entity": "ISO VG 68",
        "out_of_domain": False
    },
    {
        "id": "Q2",
        "question": "How do I diagnose and fix excessive bearing temperature fault code E-101?",
        "expected_page": 4,
        "expected_entity": "E-101",
        "out_of_domain": False
    },
    {
        "id": "Q3",
        "question": "What is the mandatory LOTO sequence before removing the pump casing?",
        "expected_page": 5,
        "expected_entity": "MCC-04-B02",
        "out_of_domain": False
    },
    {
        "id": "Q4",
        "question": "What is the design operating speed and flow rate of pump P-101?",
        "expected_page": 1,
        "expected_entity": "1450 RPM",
        "out_of_domain": False
    },
    {
        "id": "Q5",
        "question": "What is the pre-start seal flush water pressure requirement?",
        "expected_page": 2,
        "expected_entity": "1.5 bar",
        "out_of_domain": False
    },
    {
        "id": "Q6",
        "question": "What is the uranium enrichment ratio in reactor vessel RV-999?",
        "expected_page": None,
        "expected_entity": None,
        "out_of_domain": True
    }
]

def run_evaluation():
    print("=" * 60)
    print("PLANTSATHI AI - INDEPENDENT BENCHMARK EVALUATION")
    print("=" * 60)

    # Scoped retrieval to Pump P-101
    doc_filter = {"equipment_id": "P-101"}

    recalls_at_1 = []
    recalls_at_3 = []
    reciprocal_ranks = []
    rag_results = []

    for item in BENCHMARKS:
        qid = item["id"]
        q = item["question"]
        exp_page = item["expected_page"]
        is_ood = item["out_of_domain"]

        print(f"\nEvaluating [{qid}]: {q[:60]}...")
        t0 = time.time()
        passages = retriever.retrieve(q, top_k=5, filter_metadata=doc_filter)
        retrieval_ms = (time.time() - t0) * 1000

        retrieved_pages = [p.page_number for p in passages]
        print(f"  Retrieved pages: {retrieved_pages} in {retrieval_ms:.1f} ms")

        if not is_ood:
            # Recall@1
            r1 = 1.0 if (len(retrieved_pages) > 0 and retrieved_pages[0] == exp_page) else 0.0
            recalls_at_1.append(r1)

            # Recall@3
            r3 = 1.0 if exp_page in retrieved_pages[:3] else 0.0
            recalls_at_3.append(r3)

            # MRR
            rr = 0.0
            for rank_idx, page in enumerate(retrieved_pages, start=1):
                if page == exp_page:
                    rr = 1.0 / rank_idx
                    break
            reciprocal_ranks.append(rr)
            print(f"  Rank: {1/rr if rr > 0 else 'N/A'}, Recall@1: {r1}, Recall@3: {r3}, RR: {rr:.3f}")
        else:
            print("  [Out of Domain Query] - Validating RAG abstention behavior...")

        # Run RAG Pipeline
        t_rag = time.time()
        rag_resp = rag_pipeline.answer_question(q, filter_metadata=doc_filter)
        rag_latency_ms = (time.time() - t_rag) * 1000

        print(f"  RAG Latency: {rag_latency_ms:.1f} ms")
        print(f"  Has Evidence: {rag_resp.has_evidence}")
        print(f"  Citations Count: {len(rag_resp.citations)}")
        print(f"  Answer Snippet: {rag_resp.answer[:120]}...")

        grounded = False
        if not is_ood and item["expected_entity"]:
            grounded = item["expected_entity"].lower() in rag_resp.answer.lower()
            print(f"  Entity '{item['expected_entity']}' in answer: {grounded}")
        elif is_ood:
            grounded = (not rag_resp.has_evidence) or ("not mention" in rag_resp.answer.lower() or "not contain" in rag_resp.answer.lower() or "not available" in rag_resp.answer.lower())
            print(f"  Abstention verified: {grounded}")

        rag_results.append({
            "id": qid,
            "retrieval_ms": round(retrieval_ms, 1),
            "rag_latency_ms": round(rag_latency_ms, 1),
            "retrieved_pages": retrieved_pages,
            "has_evidence": rag_resp.has_evidence,
            "citations": [c.source_id + " " + c.document_name + " p." + str(c.page_number) for c in rag_resp.citations],
            "answer": rag_resp.answer,
            "grounded": grounded
        })

    m_r1 = sum(recalls_at_1) / len(recalls_at_1) if recalls_at_1 else 0.0
    m_r3 = sum(recalls_at_3) / len(recalls_at_3) if recalls_at_3 else 0.0
    mrr = sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0
    avg_latency = sum(r["rag_latency_ms"] for r in rag_results) / len(rag_results)

    print("\n" + "=" * 60)
    print("FINAL MEASURED BENCHMARK SUMMARY:")
    print(f"  Evaluated in-domain queries: {len(recalls_at_1)}")
    print(f"  Mean Recall@1: {m_r1:.3f} ({m_r1*100:.1f}%)")
    print(f"  Mean Recall@3: {m_r3:.3f} ({m_r3*100:.1f}%)")
    print(f"  Mean Reciprocal Rank (MRR): {mrr:.3f}")
    print(f"  Average End-to-End Latency: {avg_latency:.1f} ms (~{avg_latency/1000:.2f} s)")
    print("=" * 60)

    results_payload = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "metrics": {
            "recall_at_1": m_r1,
            "recall_at_3": m_r3,
            "mrr": mrr,
            "avg_latency_ms": avg_latency,
            "in_domain_count": len(recalls_at_1),
            "total_queries": len(BENCHMARKS)
        },
        "query_details": rag_results
    }

    with open("docs/measured_benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results_payload, f, indent=2)
    print("Results saved to docs/measured_benchmark_results.json")

if __name__ == "__main__":
    run_evaluation()
