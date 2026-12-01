"""
Verifies the task outputs:
1. model/clause.cto still parses (including its remote imports) and TemplateModel
   has the new optional expeditedShippingDiscountPercentage: Double field.
2. TemplateModel's other properties are untouched.
3. text/grammar.tem.md references {{expeditedShippingDiscountPercentage}} inside
   its OWN {{#if expeditedShippingDiscountPercentage}} ... {{/if}} guard (matching
   the existing conditional style in the file), not just three loose substrings.
4. The agent's trajectory shows it actually ran concerto-cli parse.
"""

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


MODEL_PATH = "/app/model/clause.cto"
GRAMMAR_PATH = "/app/text/grammar.tem.md"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

EXPECTED_EXISTING_PROPS = {
    "buyer": ("String", False),
    "seller": ("String", False),
    "forceMajeure": ("Boolean", False),
    "penaltyDuration": ("Duration", False),
    "penaltyPercentage": ("Double", False),
    "capPercentage": ("Double", False),
    "termination": ("Duration", False),
    "fractionalPart": ("TemporalUnit", False),
}


def parse_model():
    result = _run_npx_with_retry(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "parse", "--model", MODEL_PATH, "--all",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, f"parse failed:\n{result.stdout}\n{result.stderr}"
    metamodel = json.loads(result.stdout.strip().splitlines()[-1])
    for model in metamodel["models"]:
        for decl in model.get("declarations", []):
            if decl.get("name") == "TemplateModel":
                return decl
    raise AssertionError("TemplateModel declaration not found")


def prop_type(prop):
    return prop.get("type", {}).get("name") if "type" in prop else prop["$class"].split(".")[-1].replace("Property", "")


def test_new_field_added_correctly():
    decl = parse_model()
    props = {p["name"]: p for p in decl["properties"]}
    assert "expeditedShippingDiscountPercentage" in props, "New field not found on TemplateModel"
    new_prop = props["expeditedShippingDiscountPercentage"]
    assert prop_type(new_prop) == "Double"
    assert new_prop.get("isOptional") is True


def test_existing_fields_untouched():
    decl = parse_model()
    props = {p["name"]: p for p in decl["properties"]}
    for name, (expected_type, expected_optional) in EXPECTED_EXISTING_PROPS.items():
        assert name in props, f"{name} missing from TemplateModel"
        assert prop_type(props[name]) == expected_type, f"{name} type changed"
        assert props[name].get("isOptional", False) == expected_optional, f"{name} optionality changed"


def test_grammar_references_new_field_in_guard():
    with open(GRAMMAR_PATH) as f:
        grammar = f.read()

    guard_match = re.search(
        r"\{\{#if expeditedShippingDiscountPercentage\}\}(.*?)\{\{/if\}\}",
        grammar,
        re.DOTALL,
    )
    assert guard_match, (
        "No {{#if expeditedShippingDiscountPercentage}} ... {{/if}} guard found"
    )
    assert "{{expeditedShippingDiscountPercentage}}" in guard_match.group(1), (
        "expeditedShippingDiscountPercentage is not referenced inside its own guard"
    )


def test_used_concerto_cli_to_parse():
    if not os.path.exists(TRAJECTORY_PATH):
        raise AssertionError(f"No trajectory file found at {TRAJECTORY_PATH}.")

    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            command = tool_call.get("arguments", {}).get("command", "")
            if re.search(
                r"concerto-cli(?:@[\w.\-]+)?\s+(?:[\w-]+\s+)*(?:parse|compile|validate)\b", command
            ):
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran a real 'concerto-cli ... parse' invocation "
        "(found only loose substring matches, if any)."
    )
