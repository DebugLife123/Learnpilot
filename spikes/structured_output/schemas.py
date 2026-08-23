"""Pydantic contracts shared by deterministic and provider plan probes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LearningGoal(StrictModel):
    goal_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    target_knowledge_point_ids: list[str] = Field(min_length=1)
    current_knowledge_point_ids: list[str] = Field(default_factory=list)
    weekly_hours: int = Field(ge=1, le=80)
    target_weeks: int = Field(ge=1, le=52)
    preferences: list[str] = Field(default_factory=list)


class CatalogKnowledgePoint(StrictModel):
    id: str
    name: str
    description: str
    unit_id: str
    prerequisite_ids: list[str] = Field(default_factory=list)


class CatalogUnit(StrictModel):
    id: str
    title: str
    position: int = Field(ge=1)
    knowledge_point_ids: list[str] = Field(min_length=1)


class CourseCatalog(StrictModel):
    course_id: str
    title: str
    units: list[CatalogUnit] = Field(min_length=1)
    knowledge_points: list[CatalogKnowledgePoint] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_references(self) -> "CourseCatalog":
        unit_ids = {unit.id for unit in self.units}
        point_ids = {point.id for point in self.knowledge_points}
        if len(unit_ids) != len(self.units):
            raise ValueError("catalog contains duplicate unit ids")
        if len(point_ids) != len(self.knowledge_points):
            raise ValueError("catalog contains duplicate knowledge point ids")
        for point in self.knowledge_points:
            if point.unit_id not in unit_ids:
                raise ValueError(f"knowledge point {point.id} references an unknown unit")
            missing = set(point.prerequisite_ids) - point_ids
            if missing:
                raise ValueError(f"knowledge point {point.id} has unknown prerequisites: {sorted(missing)}")
        return self


class PlanItem(StrictModel):
    unit_id: str
    knowledge_point_ids: list[str] = Field(min_length=1)
    sequence: int = Field(ge=1)
    rationale: str = Field(min_length=1)
    completion_criteria: list[str] = Field(min_length=1)


class PlanProposal(StrictModel):
    goal_id: str
    status: Literal["proposed"] = "proposed"
    summary: str = Field(min_length=1)
    assumptions: list[str]
    conflicts: list[str]
    items: list[PlanItem] = Field(min_length=1)
    requires_human_confirmation: bool = True


def validate_plan_against_catalog(
    proposal: PlanProposal,
    goal: LearningGoal,
    catalog: CourseCatalog,
) -> None:
    if proposal.goal_id != goal.goal_id:
        raise ValueError("proposal goal_id does not match the requested goal")
    if not proposal.requires_human_confirmation:
        raise ValueError("phase 0 plans must require human confirmation")

    unit_by_id = {unit.id: unit for unit in catalog.units}
    point_by_id = {point.id: point for point in catalog.knowledge_points}
    sequences = [item.sequence for item in proposal.items]
    if sequences != list(range(1, len(sequences) + 1)):
        raise ValueError("plan item sequences must be contiguous and start at 1")

    covered: set[str] = set()
    completed = set(goal.current_knowledge_point_ids)
    for item in proposal.items:
        unit = unit_by_id.get(item.unit_id)
        if unit is None:
            raise ValueError(f"plan references unknown unit {item.unit_id}")
        invalid_points = set(item.knowledge_point_ids) - set(unit.knowledge_point_ids)
        if invalid_points:
            raise ValueError(f"plan item {item.unit_id} contains points outside that unit: {sorted(invalid_points)}")
        for point_id in item.knowledge_point_ids:
            point = point_by_id[point_id]
            missing = set(point.prerequisite_ids) - completed
            if missing:
                raise ValueError(f"plan teaches {point_id} before prerequisites: {sorted(missing)}")
            completed.add(point_id)
            covered.add(point_id)

    missing_targets = set(goal.target_knowledge_point_ids) - covered - set(goal.current_knowledge_point_ids)
    if missing_targets:
        raise ValueError(f"plan does not cover target points: {sorted(missing_targets)}")

