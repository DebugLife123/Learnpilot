"""Validate the author-created phase 0 course fixture without external services."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COURSE_DIR = ROOT / "data" / "demo" / "course-python-fastapi"


def load_json(name: str) -> dict:
    path = COURSE_DIR / name
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def unique_ids(items: list[dict], label: str) -> set[str]:
    ids = [item.get("id") for item in items]
    if any(not item_id for item_id in ids):
        raise ValueError(f"{label} contains an item without id")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label} contains duplicate ids")
    return set(ids)


def check_prerequisites(points: list[dict]) -> None:
    point_ids = unique_ids(points, "knowledge points")
    graph = {point["id"]: point.get("prerequisite_ids", []) for point in points}
    for point_id, prerequisites in graph.items():
        missing = set(prerequisites) - point_ids
        if missing:
            raise ValueError(f"{point_id} references missing prerequisites: {sorted(missing)}")
        if point_id in prerequisites:
            raise ValueError(f"{point_id} cannot require itself")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(point_id: str) -> None:
        if point_id in visiting:
            raise ValueError(f"prerequisite cycle detected at {point_id}")
        if point_id in visited:
            return
        visiting.add(point_id)
        for prerequisite in graph[point_id]:
            visit(prerequisite)
        visiting.remove(point_id)
        visited.add(point_id)

    for point_id in graph:
        visit(point_id)


def main() -> int:
    manifest = load_json("manifest.json")
    points_payload = load_json(manifest["knowledge_point_file"])
    assessment = load_json(manifest["assessment_file"])
    points = points_payload["knowledge_points"]
    questions = assessment["questions"]
    rubrics = assessment["rubrics"]

    if manifest["source_policy"] != "author_created":
        raise ValueError("phase 0 fixture must use the author_created source policy")

    unit_ids = set(manifest["unit_ids"])
    question_ids = unique_ids(questions, "questions")
    rubric_ids = unique_ids(rubrics, "rubrics")
    point_ids = unique_ids(points, "knowledge points")
    check_prerequisites(points)

    if assessment["course_id"] != manifest["course_id"]:
        raise ValueError("assessment course_id does not match manifest")

    for point in points:
        if point["unit_id"] not in unit_ids:
            raise ValueError(f"knowledge point {point['id']} references missing unit")

    for question in questions:
        missing_points = set(question["knowledge_point_ids"]) - point_ids
        if missing_points:
            raise ValueError(f"question {question['id']} references missing points: {sorted(missing_points)}")
        rubric_id = question.get("rubric_id")
        if rubric_id and rubric_id not in rubric_ids:
            raise ValueError(f"question {question['id']} references missing rubric {rubric_id}")

    for rubric in rubrics:
        criteria = rubric.get("criteria", [])
        if not criteria:
            raise ValueError(f"rubric {rubric['id']} must contain criteria")
        unique_ids(criteria, f"criteria for {rubric['id']}")

    print("demo dataset valid")
    print(f"course={manifest['course_id']}")
    print(f"units={len(unit_ids)} knowledge_points={len(points)} questions={len(question_ids)} rubrics={len(rubrics)}")
    print("prerequisites=acyclic")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

