"""
Verifies the task outputs:
1. /app/data.json validates against a pristine copy of the model, and /app/model.cto is unmodified.
2. The missing termMonths property was added back as an integer.
3. All other field values are unchanged.
4. The agent's trajectory shows it actually ran concerto-cli validate.
"""

import hashlib
import json
import os
import re
import subprocess
import time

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


# Pristine copy uploaded by Harbor after the agent finishes; the agent never sees it.
PRISTINE_MODEL_PATH = "/tests/model.cto"
AGENT_MODEL_PATH = "/app/model.cto"
PRISTINE_MODEL_SHA256 = "8e315ecf1ffd4f83df84d32867074fe75dcd3ea0c3191a71eebb5abd6c001934"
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
    result = _run_npx_with_retry(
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


def test_model_unchanged():
    # Guard the reference itself: if tests/model.cto drifts from the model the
    # task ships, the comparison below would silently check the wrong thing.
    with open(PRISTINE_MODEL_PATH, "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest() == PRISTINE_MODEL_SHA256, (
            "tests/model.cto does not match the expected model"
        )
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
    # prescribed approach (running the CLI) rather than guessing the fix.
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
