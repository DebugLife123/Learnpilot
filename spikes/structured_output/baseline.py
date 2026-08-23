"""Deterministic baseline used to judge whether a model adds value."""

from __future__ import annotations

from .schemas import CourseCatalog, LearningGoal, PlanItem, PlanProposal


def prerequisite_closure(targets: set[str], catalog: CourseCatalog) -> set[str]:
    point_by_id = {point.id: point for point in catalog.knowledge_points}
    unknown = targets - point_by_id.keys()
    if unknown:
        raise ValueError(f"goal references unknown knowledge points: {sorted(unknown)}")

    needed = set(targets)
    pending = list(targets)
    while pending:
        point_id = pending.pop()
        for prerequisite in point_by_id[point_id].prerequisite_ids:
            if prerequisite not in needed:
                needed.add(prerequisite)
                pending.append(prerequisite)
    return needed


def generate_baseline_plan(goal: LearningGoal, catalog: CourseCatalog) -> PlanProposal:
    current = set(goal.current_knowledge_point_ids)
    required = prerequisite_closure(set(goal.target_knowledge_point_ids), catalog) - current
    point_by_id = {point.id: point for point in catalog.knowledge_points}

    items: list[PlanItem] = []
    learned = set(current)
    remaining = set(required)
    for unit in sorted(catalog.units, key=lambda item: item.position):
        unit_points: list[str] = []
        made_progress = True
        while made_progress:
            made_progress = False
            for point_id in unit.knowledge_point_ids:
                if point_id not in remaining or point_id in unit_points:
                    continue
                point = point_by_id[point_id]
                if set(point.prerequisite_ids) <= (learned | set(unit_points)):
                    unit_points.append(point_id)
                    made_progress = True
        if not unit_points:
            continue
        items.append(
            PlanItem(
                unit_id=unit.id,
                knowledge_point_ids=unit_points,
                sequence=len(items) + 1,
                rationale=f"该单元覆盖目标所需知识点：{', '.join(unit_points)}。",
                completion_criteria=[
                    "完成该单元材料",
                    "通过关联知识点的检查题",
                ],
            )
        )
        learned.update(unit_points)
        remaining.difference_update(unit_points)

    conflicts = []
    if remaining:
        conflicts.append(f"无法在当前课程中安排知识点：{', '.join(sorted(remaining))}")

    return PlanProposal(
        goal_id=goal.goal_id,
        summary=f"围绕“{goal.title}”生成的确定性基线计划，共 {len(items)} 个阶段。",
        assumptions=[
            f"学习者每周可投入 {goal.weekly_hours} 小时。",
            f"目标周期为 {goal.target_weeks} 周。",
            "课程工作量尚未经过真实学习者校准。",
        ],
        conflicts=conflicts,
        items=items,
    )

