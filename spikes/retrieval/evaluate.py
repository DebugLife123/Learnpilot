"""Run fixed retrieval checks and record traceable evidence."""

from __future__ import annotations

import json
import time
from pathlib import Path

from .baseline import ROOT, TfidfRetriever, load_chunks


EVAL_DATASET = ROOT / "data" / "evals" / "stage-0-retrieval.json"


def load_eval_cases() -> tuple[str, list[dict]]:
    payload = json.loads(EVAL_DATASET.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise ValueError("unsupported retrieval evaluation schema")
    return payload["dataset_id"], payload["cases"]


def main() -> int:
    started = time.perf_counter()
    retriever = TfidfRetriever(load_chunks())
    dataset_id, eval_cases = load_eval_cases()
    threshold = 0.12
    records = []
    passed = 0
    for case in eval_cases:
        results = retriever.search(case["query"])
        top = results[0]
        rejected = top.score < threshold
        if case["should_reject"]:
            case_passed = rejected
        else:
            available_hits = {
                (result.chunk.document, result.chunk.section)
                for result in results
                if result.score >= threshold
            }
            required_hits = {
                (hit["document"], hit["section"])
                for hit in case["required_hits"]
            }
            case_passed = not rejected and required_hits <= available_hits
        passed += int(case_passed)
        records.append(
            {
                **case,
                "passed": case_passed,
                "rejected": rejected,
                "top_results": [
                    {
                        "chunk_id": result.chunk.id,
                        "document": result.chunk.document,
                        "section": result.chunk.section,
                        "score": round(result.score, 6),
                        "content_preview": result.chunk.content[:160],
                    }
                    for result in results
                ],
            }
        )

    report = {
        "method": "character-bigram-tfidf",
        "dataset_id": dataset_id,
        "threshold": threshold,
        "status": "passed" if passed == len(eval_cases) else "failed",
        "passed": passed,
        "total": len(eval_cases),
        "duration_ms": round((time.perf_counter() - started) * 1000, 3),
        "cases": records,
    }
    output = ROOT / "artifacts" / "stage-0" / "retrieval-evaluation.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"result_file={output}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
