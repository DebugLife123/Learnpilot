"""Minimal OpenAI-compatible provider adapter for the phase 0 probe."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .schemas import CourseCatalog, LearningGoal, PlanProposal


class ProviderConfigurationError(RuntimeError):
    pass


class ProviderRequestError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    api_key: str
    model: str
    timeout_seconds: float

    @classmethod
    def from_environment(cls) -> "ProviderConfig":
        values = {
            "base_url": os.getenv("LEARNPILOT_LLM_BASE_URL", "").rstrip("/"),
            "api_key": os.getenv("LEARNPILOT_LLM_API_KEY", ""),
            "model": os.getenv("LEARNPILOT_LLM_MODEL", ""),
        }
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise ProviderConfigurationError(f"missing provider settings: {', '.join(missing)}")
        return cls(
            **values,
            timeout_seconds=float(os.getenv("LEARNPILOT_LLM_TIMEOUT_SECONDS", "30")),
        )


def build_messages(goal: LearningGoal, catalog: CourseCatalog) -> list[dict[str, str]]:
    system = (
        "你是学习计划候选生成器。只能使用输入目录中的 unit_id 和 knowledge_point_id。"
        "必须遵守先修关系，覆盖目标知识点，输出一个 JSON 对象，不要使用 Markdown。"
        "计划只是建议，requires_human_confirmation 必须为 true。"
    )
    user = json.dumps(
        {
            "goal": goal.model_dump(),
            "catalog": catalog.model_dump(),
            "output_schema": PlanProposal.model_json_schema(),
        },
        ensure_ascii=False,
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def parse_provider_response(body: dict) -> tuple[PlanProposal, dict]:
    try:
        message = body["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as error:
        raise ProviderRequestError("provider response is missing choices[0].message") from error

    refusal = message.get("refusal")
    if refusal:
        raise ProviderRequestError(f"provider refused the request: {refusal}")

    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ProviderRequestError("provider response did not contain text content")
    try:
        proposal = PlanProposal.model_validate_json(content)
    except ValueError as error:
        raise ProviderRequestError("provider content did not match PlanProposal") from error
    return proposal, body.get("usage", {})


def request_plan(config: ProviderConfig, goal: LearningGoal, catalog: CourseCatalog) -> tuple[PlanProposal, dict]:
    payload = {
        "model": config.model,
        "messages": build_messages(goal, catalog),
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    request = Request(
        f"{config.base_url}/chat/completions",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {config.api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=config.timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        raise ProviderRequestError(f"provider returned HTTP {error.code}: {detail}") from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise ProviderRequestError(f"provider request failed: {error}") from error

    return parse_provider_response(body)
