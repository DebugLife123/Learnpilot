import unittest
from unittest.mock import patch

from spikes.structured_output.baseline import generate_baseline_plan
from spikes.structured_output.catalog import load_catalog, load_goal
from spikes.structured_output.provider import (
    ProviderConfig,
    ProviderRequestError,
    parse_provider_response,
    request_plan,
)
from spikes.structured_output.schemas import validate_plan_against_catalog


class StructuredOutputTests(unittest.TestCase):
    def test_baseline_plan_passes_business_validation(self) -> None:
        goal = load_goal()
        catalog = load_catalog()
        proposal = generate_baseline_plan(goal, catalog)

        validate_plan_against_catalog(proposal, goal, catalog)

        self.assertTrue(proposal.requires_human_confirmation)
        covered = {point for item in proposal.items for point in item.knowledge_point_ids}
        self.assertGreaterEqual(covered, set(goal.target_knowledge_point_ids))

    def test_unknown_goal_point_fails_explicitly(self) -> None:
        goal = load_goal().model_copy(update={"target_knowledge_point_ids": ["kp-does-not-exist"]})

        with self.assertRaisesRegex(ValueError, "unknown knowledge points"):
            generate_baseline_plan(goal, load_catalog())

    def test_plan_cannot_skip_prerequisite_order(self) -> None:
        goal = load_goal()
        catalog = load_catalog()
        proposal = generate_baseline_plan(goal, catalog)
        reversed_plan = proposal.model_copy(
            update={
                "items": [
                    item.model_copy(update={"sequence": index})
                    for index, item in enumerate(reversed(proposal.items), start=1)
                ]
            }
        )

        with self.assertRaisesRegex(ValueError, "before prerequisites"):
            validate_plan_against_catalog(reversed_plan, goal, catalog)

    def test_provider_format_error_is_explicit(self) -> None:
        body = {"choices": [{"message": {"content": "not-json"}}]}

        with self.assertRaisesRegex(ProviderRequestError, "did not match PlanProposal"):
            parse_provider_response(body)

    def test_provider_refusal_is_explicit(self) -> None:
        body = {"choices": [{"message": {"refusal": "request rejected"}}]}

        with self.assertRaisesRegex(ProviderRequestError, "refused"):
            parse_provider_response(body)

    def test_provider_timeout_is_explicit(self) -> None:
        config = ProviderConfig(
            base_url="https://provider.invalid/v1",
            api_key="test-key",
            model="test-model",
            timeout_seconds=0.1,
        )
        with patch("spikes.structured_output.provider.urlopen", side_effect=TimeoutError("timed out")):
            with self.assertRaisesRegex(ProviderRequestError, "request failed"):
                request_plan(config, load_goal(), load_catalog())


if __name__ == "__main__":
    unittest.main()
