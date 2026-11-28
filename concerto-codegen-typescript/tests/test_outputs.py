"""
Verifies the task outputs:
1. /app/src/generated contains TypeScript output for the NDA namespace.
2. The generated TypeScript compiles cleanly (tsc --noEmit).
3. The generated interface has the expected fields (spot check -- generated
   code's shape is fully determined by concerto-cli, not agent creativity).
4. package.json has a generate:types script that re-runs the compile.
5. The agent's trajectory shows it actually ran concerto-cli compile.
"""

import glob
import json
import subprocess

GENERATED_DIR = "/app/src/generated"
PACKAGE_JSON_PATH = "/app/package.json"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"


def find_nda_ts_file():
    matches = glob.glob(f"{GENERATED_DIR}/*nda*.ts")
    assert matches, f"No generated .ts file for the nda namespace found in {GENERATED_DIR}"
    return matches[0]


def test_generated_ts_file_exists_and_has_expected_shape():
    path = find_nda_ts_file()
    with open(path) as f:
        content = f.read()

    assert "INDAData" in content
    for field in ("disclosingParty", "receivingParty", "effectiveDate", "termMonths", "governingLaw"):
        assert field in content, f"Generated interface is missing field {field}"


def test_generated_typescript_compiles():
    ts_files = glob.glob(f"{GENERATED_DIR}/*.ts")
    assert ts_files, "No generated .ts files found"

    result = subprocess.run(
        ["npx", "tsc", "--noEmit", "--skipLibCheck", *ts_files],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, (
        f"Generated TypeScript failed to compile:\n{result.stdout}\n{result.stderr}"
    )


def test_package_json_has_generate_script():
    with open(PACKAGE_JSON_PATH) as f:
        pkg = json.load(f)

    scripts = pkg.get("scripts", {})
    assert "generate:types" in scripts, "package.json is missing a generate:types script"
    script = scripts["generate:types"]
    assert "concerto-cli" in script
    assert "compile" in script


def test_used_concerto_cli_to_compile():
    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            args_text = json.dumps(tool_call.get("arguments", {}))
            if "concerto-cli" in args_text and "compile" in args_text:
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran concerto-cli compile."
    )
