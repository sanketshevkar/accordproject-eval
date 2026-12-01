"""
Verifies the scaffolded template:
1. model/model.cto parses and defines TemplateModel.flatFee (Double, required).
2. model/model.cto also defines FlatFeeRequest.isLate (Boolean, required) and
   FlatFeeResponse.feeDue (Double, required).
3. text/grammar.tem.md references {{flatFee}}.
4. text/sample.json validates against the model.
5. package.json has the required accordproject metadata.
6. The agent's trajectory shows it actually ran concerto-cli parse.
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


TEMPLATE_DIR = "/app/template"
MODEL_PATH = f"{TEMPLATE_DIR}/model/model.cto"
GRAMMAR_PATH = f"{TEMPLATE_DIR}/text/grammar.tem.md"
SAMPLE_PATH = f"{TEMPLATE_DIR}/text/sample.json"
PACKAGE_PATH = f"{TEMPLATE_DIR}/package.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

INTROSPECT_SCRIPT = r"""
const { ModelManager } = require("@accordproject/concerto-core");
const fs = require("fs");
try {
  const mm = new ModelManager();
  mm.addCTOModel(fs.readFileSync(process.argv[1], "utf8"), process.argv[1]);
  mm.validateModelFiles();

  function describe(typeName, propName) {
    const decl = mm.getType(typeName);
    const prop = decl.getProperty(propName);
    return { type: prop.getType(), optional: prop.isOptional() };
  }

  console.log(JSON.stringify({
    ok: true,
    flatFee: describe("org.example.flatfee@1.0.0.TemplateModel", "flatFee"),
    isLate: describe("org.example.flatfee@1.0.0.FlatFeeRequest", "isLate"),
    feeDue: describe("org.example.flatfee@1.0.0.FlatFeeResponse", "feeDue"),
  }));
} catch (e) {
  console.log(JSON.stringify({ ok: false, error: e.message }));
}
"""


def run_introspection():
    result = subprocess.run(
        ["node", "-e", INTROSPECT_SCRIPT, MODEL_PATH],
        capture_output=True,
        text=True,
        cwd="/app",
        timeout=60,
    )
    return json.loads(result.stdout)


def test_model_defines_flat_fee():
    info = run_introspection()
    assert info["ok"], f"Model failed to load: {info.get('error')}"
    assert info["flatFee"]["type"] == "Double"
    assert info["flatFee"]["optional"] is False


def test_model_defines_flat_fee_request():
    info = run_introspection()
    assert info["ok"], f"Model failed to load: {info.get('error')}"
    assert info["isLate"]["type"] == "Boolean"
    assert info["isLate"]["optional"] is False


def test_model_defines_flat_fee_response():
    info = run_introspection()
    assert info["ok"], f"Model failed to load: {info.get('error')}"
    assert info["feeDue"]["type"] == "Double"
    assert info["feeDue"]["optional"] is False


def test_grammar_references_flat_fee():
    with open(GRAMMAR_PATH) as f:
        grammar = f.read()
    assert "{{flatFee}}" in grammar


def test_sample_validates_against_model():
    result = _run_npx_with_retry(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "validate", "--model", MODEL_PATH, "--input", SAMPLE_PATH,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    output = result.stdout + result.stderr
    assert "Input is valid" in output, f"Sample did not validate. Output:\n{output}"


def test_package_json_metadata():
    with open(PACKAGE_PATH) as f:
        pkg = json.load(f)
    ap = pkg.get("accordproject", {})
    assert ap.get("template") == "clause"
    assert ap.get("runtime") == "typescript"
    assert "cicero" in ap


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
