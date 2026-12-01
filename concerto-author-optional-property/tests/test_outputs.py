"""
Verifies the task outputs:
1. The model parses and validates.
2. middleName is now genuinely optional (introspection), not required-with-default.
3. Behaviorally: validating an instance that omits middleName does NOT inject
   a default value into the populated output -- proving it's truly optional,
   not just defaulted.
4. name/email are untouched.
5. The agent's trajectory shows it actually ran a semantic concerto-cli check (compile or validate; parse is syntax-only).
"""

import json
import os
import re
import subprocess
import time
import tempfile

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


MODEL_PATH = "/app/model.cto"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

INTROSPECT_SCRIPT = r"""
const { ModelManager } = require("@accordproject/concerto-core");
const fs = require("fs");
try {
  const mm = new ModelManager();
  mm.addCTOModel(fs.readFileSync("/app/model.cto", "utf8"), "/app/model.cto");
  mm.validateModelFiles();
  const decl = mm.getType("org.example.customer@1.0.0.Customer");
  const propInfo = (p) => ({ name: p.getName(), type: p.getType(), optional: p.isOptional() });
  console.log(JSON.stringify({ ok: true, props: decl.getProperties().map(propInfo) }));
} catch (e) {
  console.log(JSON.stringify({ ok: false, error: e.message }));
}
"""

DATA_NO_MIDDLE_NAME = {
    "$class": "org.example.customer@1.0.0.Customer",
    "name": "Ada",
    "email": "ada@example.com",
}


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


def test_middle_name_is_optional():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}
    assert props["middleName"]["type"] == "String"
    assert props["middleName"]["optional"] is True, "middleName should be optional"


def test_other_fields_unchanged():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}
    assert props["name"]["type"] == "String" and props["name"]["optional"] is False
    assert props["email"]["type"] == "String" and props["email"]["optional"] is False


def test_omitted_middle_name_is_not_defaulted():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(DATA_NO_MIDDLE_NAME, f)
        data_path = f.name

    result = _run_npx_with_retry(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "validate", "--model", MODEL_PATH, "--input", data_path,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert "Input is valid" in output, f"Validation did not pass. Output:\n{output}"

    # The last line of stdout is the populated instance JSON.
    last_line = result.stdout.strip().splitlines()[-1]
    populated = json.loads(last_line)
    assert "middleName" not in populated, (
        "middleName was injected with a default value -- it's still a "
        "required field with a default, not genuinely optional."
    )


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
