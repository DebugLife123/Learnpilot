"""Load the phase 0 fixture into the structured-output probe contract."""

from __future__ import annotations

import json
from pathlib import Path

from .schemas import CatalogKnowledgePoint, CatalogUnit, CourseCatalog, LearningGoal


ROOT = Path(__file__).resolve().parents[2]
COURSE_DIR = ROOT / "data" / "demo" / "course-python-fastapi"


def read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_goal(path: Path | None = None) -> LearningGoal:
    goal_path = path or ROOT / "data" / "demo" / "learner_goal.json"
    return LearningGoal.model_validate(read_json(goal_path))


def load_catalog() -> CourseCatalog:
    manifest = read_json(COURSE_DIR / "manifest.json")
    point_payload = read_json(COURSE_DIR / manifest["knowledge_point_file"])
    points = [CatalogKnowledgePoint.model_validate(item) for item in point_payload["knowledge_points"]]

    grouped: dict[str, list[str]] = {unit_id: [] for unit_id in manifest["unit_ids"]}
    for point in points:
        grouped[point.unit_id].append(point.id)

    title_by_id = {
        "unit-http-rest": "HTTP 与 REST 基础",
        "unit-fastapi-routes": "FastAPI 路由与校验",
        "unit-data-auth": "数据访问、认证与租户边界",
        "unit-testing-deploy": "测试、可观测性与部署",
    }
    units = [
        CatalogUnit(
            id=unit_id,
            title=title_by_id[unit_id],
            position=position,
            knowledge_point_ids=grouped[unit_id],
        )
        for position, unit_id in enumerate(manifest["unit_ids"], start=1)
    ]
    return CourseCatalog(
        course_id=manifest["course_id"],
        title=manifest["title"],
        units=units,
        knowledge_points=points,
    )

