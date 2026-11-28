"""
Verifies the task outputs:
1. /app/data.json validates successfully against /app/model.cto.
2. governingLaw is now a valid enum value (not necessarily the original one).
3. All other field values are unchanged.
4. The agent's trajectory shows it actually ran concerto-cli validate.
"""

import json
import subprocess

MODEL_PATH = "/app/model.cto"
DATA_PATH = "/app/data.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

VALID_GOVERNING_LAWS = {"NEW_YORK", "CALIFORNIA", "DELAWARE", "ENGLAND_AND_WALES"}

EXPECTED = {
    "disclosingParty": {
        "name": "Exercitation sit laboris.",
        "email": "Amet eiusmod do tempor.",
    },
    "receivingParty": {
        "name": "Sed.",
        "email": "Sed.",
    },
    "effectiveDate": "2026-10-20T21:56:29.700+05:30",
    "termMonths": 43552,
    "includeNonSolicitation": False,
}


def test_validates_against_model():
    result = subprocess.run(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "validate", "--model", MODEL_PATH, "--input", DATA_PATH,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert "Input is valid" in output, f"Validation did not pass. Output:\n{output}"


def test_governing_law_is_valid_enum_value():
    with open(DATA_PATH) as f:
        data = json.load(f)
    assert data["governingLaw"] in VALID_GOVERNING_LAWS


def test_other_values_preserved():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert data["disclosingParty"]["name"] == EXPECTED["disclosingParty"]["name"]
    assert data["disclosingParty"]["email"] == EXPECTED["disclosingParty"]["email"]
    assert data["receivingParty"]["name"] == EXPECTED["receivingParty"]["name"]
    assert data["receivingParty"]["email"] == EXPECTED["receivingParty"]["email"]
    assert data["effectiveDate"] == EXPECTED["effectiveDate"]
    assert data["termMonths"] == EXPECTED["termMonths"]
    assert data["includeNonSolicitation"] == EXPECTED["includeNonSolicitation"]


def test_used_concerto_cli_to_validate():
    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            args_text = json.dumps(tool_call.get("arguments", {}))
            if "concerto-cli" in args_text and "validate" in args_text:
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran concerto-cli validate."
    )
