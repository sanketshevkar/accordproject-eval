"""
Verifies the scaffolded template:
1. model/model.cto parses and defines TemplateModel.flatFee (Double, required).
2. text/grammar.tem.md references {{flatFee}}.
3. text/sample.json validates against the model.
4. package.json has the required accordproject metadata.
5. The agent's trajectory shows it actually ran concerto-cli parse.
"""

import json
import subprocess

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
  const decl = mm.getType("org.example.flatfee@1.0.0.TemplateModel");
  const prop = decl.getProperty("flatFee");
  console.log(JSON.stringify({ ok: true, type: prop.getType(), optional: prop.isOptional() }));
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
    assert info["type"] == "Double"
    assert info["optional"] is False


def test_grammar_references_flat_fee():
    with open(GRAMMAR_PATH) as f:
        grammar = f.read()
    assert "{{flatFee}}" in grammar


def test_sample_validates_against_model():
    result = subprocess.run(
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
    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            args_text = json.dumps(tool_call.get("arguments", {}))
            if "concerto-cli" in args_text and "parse" in args_text:
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran concerto-cli parse."
    )
