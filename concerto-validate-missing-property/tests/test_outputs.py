"""
Verifies the task outputs:
1. /app/data.json validates successfully against /app/model.cto.
2. The missing termMonths property was added back as an integer.
3. All other field values are unchanged.
4. The agent's trajectory shows it actually ran concerto-cli validate.
"""

import json
import subprocess

MODEL_PATH = "/app/model.cto"
DATA_PATH = "/app/data.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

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
    "governingLaw": "ENGLAND_AND_WALES",
    "includeNonSolicitation": False,
}


def test_validates_against_model():
    # concerto-cli always exits 0, even on invalid input -- the pass/fail
    # signal is only in the printed "Input is valid" / "Input is invalid" message.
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


def test_term_months_added_as_integer():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert "termMonths" in data, "termMonths is still missing"
    assert isinstance(data["termMonths"], int), (
        f"termMonths should be an integer, got {type(data['termMonths'])}"
    )


def test_other_values_preserved():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert data["disclosingParty"]["name"] == EXPECTED["disclosingParty"]["name"]
    assert data["disclosingParty"]["email"] == EXPECTED["disclosingParty"]["email"]
    assert data["receivingParty"]["name"] == EXPECTED["receivingParty"]["name"]
    assert data["receivingParty"]["email"] == EXPECTED["receivingParty"]["email"]
    assert data["effectiveDate"] == EXPECTED["effectiveDate"]
    assert data["governingLaw"] == EXPECTED["governingLaw"]
    assert data["includeNonSolicitation"] == EXPECTED["includeNonSolicitation"]


def test_used_concerto_cli_to_validate():
    # Confirms the agent actually followed the concerto-validate skill's
    # prescribed approach (running the CLI) rather than guessing the fix.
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
