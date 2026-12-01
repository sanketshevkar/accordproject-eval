"""
Verifies the task outputs by loading /app/model.cto with concerto-core and
introspecting decorators (not a text diff):
1. The model parses and validates.
2. monthlyRent has @Term("Monthly Rent").
3. securityDeposit has @Term("Security Deposit").
4. tenantName has no @Term decorator.
5. No property's type or name changed.
6. The agent's trajectory shows it actually ran a semantic concerto-cli check (compile or validate; parse is syntax-only).
"""

import json
import os
import re
import subprocess

TRAJECTORY_PATH = "/logs/agent/trajectory.json"

INTROSPECT_SCRIPT = r"""
const { ModelManager } = require("@accordproject/concerto-core");
const fs = require("fs");
try {
  const mm = new ModelManager();
  mm.addCTOModel(fs.readFileSync("/app/model.cto", "utf8"), "/app/model.cto");
  mm.validateModelFiles();
  const decl = mm.getType("org.example.rental@1.0.0.RentalAgreement");
  const propInfo = (p) => {
    const dec = p.getDecorator("Term");
    return {
      name: p.getName(),
      type: p.getType(),
      term: dec ? dec.getArguments()[0] : null,
    };
  };
  console.log(JSON.stringify({ ok: true, props: decl.getProperties().map(propInfo) }));
} catch (e) {
  console.log(JSON.stringify({ ok: false, error: e.message }));
}
"""


def run_introspection():
    result = subprocess.run(
        ["node", "-e", INTROSPECT_SCRIPT],
        capture_output=True,
        text=True,
        cwd="/app",
        timeout=60,
    )
    return json.loads(result.stdout)


def test_model_parses_and_validates():
    info = run_introspection()
    assert info["ok"], f"Model failed to load: {info.get('error')}"


def test_decorators_applied_correctly():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}

    assert props["monthlyRent"]["term"] == "Monthly Rent"
    assert props["securityDeposit"]["term"] == "Security Deposit"
    assert props["tenantName"]["term"] is None


def test_property_types_unchanged():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}

    assert props["monthlyRent"]["type"] == "Double"
    assert props["securityDeposit"]["type"] == "Double"
    assert props["tenantName"]["type"] == "String"


def test_used_concerto_cli_to_check_model():
    if not os.path.exists(TRAJECTORY_PATH):
        raise AssertionError(f"No trajectory file found at {TRAJECTORY_PATH}.")

    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            command = tool_call.get("arguments", {}).get("command", "")
            if re.search(
                r"concerto-cli(?:@[\w.\-]+)?\s+(?:[\w-]+\s+)*(?:compile|validate)\b", command
            ):
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran a real 'concerto-cli ... compile|validate' invocation "
        "(found only loose substring matches, if any)."
    )
