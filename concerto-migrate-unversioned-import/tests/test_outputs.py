"""
Verifies the task outputs:
1. Validating data.json against common.cto + order.cto now succeeds.
2. common.cto and data.json were not modified.
3. The agent's trajectory shows it actually ran concerto-cli validate.
"""

import json
import re
import subprocess

COMMON_PATH = "/app/common.cto"
ORDER_PATH = "/app/order.cto"
DATA_PATH = "/app/data.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

ORIGINAL_COMMON_CTO = """namespace org.example.common@1.0.0

concept Money {
  o String currencyCode
  o Double amount
}
"""

ORIGINAL_DATA_JSON = {
    "$class": "org.example.order@1.0.0.Order",
    "id": "ORD-1",
    "total": {
        "$class": "org.example.common@1.0.0.Money",
        "currencyCode": "USD",
        "amount": 99.5,
    },
}


def test_validates_against_models():
    result = subprocess.run(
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


def test_common_cto_not_modified():
    with open(COMMON_PATH) as f:
        assert f.read() == ORIGINAL_COMMON_CTO


def test_data_json_not_modified():
    with open(DATA_PATH) as f:
        data = json.load(f)
    assert data == ORIGINAL_DATA_JSON


def test_used_concerto_cli_to_validate():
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
