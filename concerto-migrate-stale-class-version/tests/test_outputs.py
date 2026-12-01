"""
Verifies the task outputs:
1. Validating data.json against common.cto + order.cto now succeeds.
2. common.cto and order.cto were not modified.
3. Only the $class namespace-version was fixed -- other data values preserved.
4. The agent's trajectory shows it actually ran concerto-cli validate.
"""

import json
import os
import re
import subprocess
import time

COMMON_PATH = "/app/common.cto"
ORDER_PATH = "/app/order.cto"
DATA_PATH = "/app/data.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"


def _run_npx_with_retry(args, **kwargs):
    """Retries an npx invocation up to 3 times on a nonzero exit code, since a
    transient network failure fetching the package looks identical to any
    other subprocess failure here."""
    attempt = None
    for _ in range(3):
        attempt = subprocess.run(args, **kwargs)
        if attempt.returncode == 0:
            return attempt
        time.sleep(2)
    return attempt

ORIGINAL_COMMON_CTO = """namespace org.example.common@1.0.0

concept Money {
  o String currencyCode
  o Double amount
}
"""

ORIGINAL_ORDER_CTO = """namespace org.example.order@1.0.0

import org.example.common@1.0.0.{Money}

concept Order {
  o String id
  o Money total
}
"""


def test_validates_against_models():
    result = _run_npx_with_retry(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "validate", "--model", COMMON_PATH, ORDER_PATH, "--input", DATA_PATH,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert "Input is valid" in output, f"Validation did not pass. Output:\n{output}"


def test_models_not_modified():
    with open(COMMON_PATH) as f:
        assert f.read() == ORIGINAL_COMMON_CTO
    with open(ORDER_PATH) as f:
        assert f.read() == ORIGINAL_ORDER_CTO


def test_other_data_values_preserved():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert data["id"] == "ORD-1"
    assert data["total"]["currencyCode"] == "USD"
    assert data["total"]["amount"] == 99.5
    assert data["total"]["$class"] == "org.example.common@1.0.0.Money"


def test_used_concerto_cli_to_validate():
    if not os.path.exists(TRAJECTORY_PATH):
        raise AssertionError(f"No trajectory file found at {TRAJECTORY_PATH}.")

    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            command = tool_call.get("arguments", {}).get("command", "")
            if re.search(
                r"concerto-cli(?:@[\w.\-]+)?\s+(?:[\w-]+\s+)*validate\b", command
            ):
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran a real 'concerto-cli ... validate' invocation "
        "(found only loose substring matches, if any)."
    )
