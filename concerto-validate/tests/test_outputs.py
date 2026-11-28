"""
Verifies the task outputs:
1. /app/data.json validates against a pristine copy of the model, and /app/model.cto is unmodified.
2. Only the broken field was fixed -- all other values are unchanged.
"""

import json
import subprocess

# Pristine copy uploaded by Harbor after the agent finishes; the agent never sees it.
PRISTINE_MODEL_PATH = "/tests/model.cto"
AGENT_MODEL_PATH = "/app/model.cto"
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
    "termMonths": 43552,
    "governingLaw": "ENGLAND_AND_WALES",
    "includeNonSolicitation": False,
}


def test_validates_against_model():
    # concerto-cli always exits 0, even on invalid input -- the pass/fail
    # signal is only in the printed "Input is valid" / "Input is invalid" message.
    result = subprocess.run(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "validate", "--model", PRISTINE_MODEL_PATH, "--input", DATA_PATH,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert "Input is valid" in output, f"Validation did not pass. Output:\n{output}"


def test_data_values_preserved():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert data["disclosingParty"]["name"] == EXPECTED["disclosingParty"]["name"]
    assert data["disclosingParty"]["email"] == EXPECTED["disclosingParty"]["email"]
    assert data["receivingParty"]["name"] == EXPECTED["receivingParty"]["name"]
    assert data["receivingParty"]["email"] == EXPECTED["receivingParty"]["email"]
    assert data["effectiveDate"] == EXPECTED["effectiveDate"]
    assert data["termMonths"] == EXPECTED["termMonths"]
    assert data["governingLaw"] == EXPECTED["governingLaw"]
    assert data["includeNonSolicitation"] == EXPECTED["includeNonSolicitation"]


def test_model_unchanged():
    # The agent can write /app/model.cto; make sure it fixed the instance
    # rather than editing the model to accept the bad data.
    with open(PRISTINE_MODEL_PATH, "rb") as f:
        pristine = f.read()
    with open(AGENT_MODEL_PATH, "rb") as f:
        agent_copy = f.read()
    assert agent_copy == pristine, "/app/model.cto was modified; fix data.json instead"


def test_class_fields_intact():
    with open(DATA_PATH) as f:
        data = json.load(f)

    assert data["$class"] == "org.accordproject.nda@1.0.0.NDAData"
    assert data["disclosingParty"]["$class"] == "org.accordproject.nda@1.0.0.Party"
    assert data["receivingParty"]["$class"] == "org.accordproject.nda@1.0.0.Party"


def test_used_concerto_cli_to_validate():
    # Confirms the agent actually followed the concerto-validate skill's
    # prescribed approach (running the CLI) rather than fixing the $class
    # by inspection/guessing alone.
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
