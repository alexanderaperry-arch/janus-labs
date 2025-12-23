"""Adapter to convert BehaviorSpec to DeepEval test cases."""

from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

from forge.behavior import BehaviorSpec
from harness.types import RunArtifactBundle


def behavior_to_test_case(
    behavior: BehaviorSpec,
    bundle: RunArtifactBundle,
) -> LLMTestCase:
    """
    Convert a BehaviorSpec + RunArtifactBundle to a DeepEval LLMTestCase.

    Args:
        behavior: The behavior specification with rubric
        bundle: The captured agent execution artifacts

    Returns:
        LLMTestCase ready for DeepEval evaluation
    """
    transcript_text = "\n".join(
        f"[{msg['role']}]: {msg['content']}"
        for msg in bundle["transcript"]
    )

    tool_summary = "\n".join(
        f"- {trace['tool_name']}({trace['arguments']}) -> {trace['result']}"
        for trace in bundle["tool_traces"]
    )

    return LLMTestCase(
        input=f"Behavior: {behavior.name}\n\nTask transcript:\n{transcript_text}",
        actual_output=f"Tool usage:\n{tool_summary}\n\nExit: {bundle['exit_code']}",
        expected_output=behavior.description,
        context=[behavior.get_rubric_prompt()],
    )


def create_geval_metric(behavior: BehaviorSpec) -> GEval:
    """
    Create a GEval metric configured for this behavior's rubric.

    Args:
        behavior: The behavior specification

    Returns:
        Configured GEval metric for scoring
    """
    return GEval(
        name=behavior.behavior_id,
        criteria=behavior.description,
        evaluation_params=[
            LLMTestCaseParams.INPUT,
            LLMTestCaseParams.ACTUAL_OUTPUT,
            LLMTestCaseParams.EXPECTED_OUTPUT,
            LLMTestCaseParams.CONTEXT,
        ],
        evaluation_steps=[
            f"Review the agent's behavior against: {behavior.description}",
            "Apply the rubric from the context to score 1-10",
            f"Minimum acceptable score is {behavior.threshold}",
        ],
        threshold=behavior.threshold / 10.0,
    )


def create_test_cases(
    behavior: BehaviorSpec,
    bundles: list[RunArtifactBundle],
) -> list[LLMTestCase]:
    """
    Create test cases for all rollout bundles.

    Args:
        behavior: The behavior to test
        bundles: List of execution bundles from rollouts

    Returns:
        List of LLMTestCase objects for DeepEval
    """
    return [behavior_to_test_case(behavior, bundle) for bundle in bundles]
