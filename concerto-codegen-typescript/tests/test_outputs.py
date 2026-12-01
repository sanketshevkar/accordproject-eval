"""
Verifies the task outputs:
1. /app/src/generated contains TypeScript output for the NDA namespace.
2. The generated TypeScript compiles cleanly (tsc --noEmit).
3. The generated interface has the expected fields (spot check -- generated
   code's shape is fully determined by concerto-cli, not agent creativity).
4. package.json has a generate:types script that actually runs and re-generates the types.
5. The agent's trajectory shows it actually ran concerto-cli compile.
"""

import glob
import json
import os
import re
import shutil
import subprocess

GENERATED_DIR = "/app/src/generated"
PACKAGE_JSON_PATH = "/app/package.json"
MODEL_PATH = "/app/model.cto"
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
    assert "compile" in scripts["generate:types"]


def test_generate_script_actually_runs(tmp_path):
    # A substring check can't catch a script that points at a binary that
    # doesn't exist (the published binary is `concerto`, not `concerto-cli`),
    # so run it for real in a scratch copy of the project.
    shutil.copy(PACKAGE_JSON_PATH, tmp_path / "package.json")
    shutil.copy(MODEL_PATH, tmp_path / "model.cto")

    result = subprocess.run(
        ["npm", "run", "generate:types"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, (
        f"npm run generate:types failed:\n{result.stdout}\n{result.stderr}"
    )
    assert glob.glob(str(tmp_path / "src" / "generated" / "*nda*.ts")), (
        "generate:types did not produce the nda TypeScript file"
    )


def test_used_concerto_cli_to_compile():
    if not os.path.exists(TRAJECTORY_PATH):
        raise AssertionError(f"No trajectory file found at {TRAJECTORY_PATH}.")

    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            command = tool_call.get("arguments", {}).get("command", "")
            if re.search(
                r"concerto-cli(?:@[\w.\-]+)?\s+(?:[\w-]+\s+)*compile\b", command
            ):
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran a real 'concerto-cli ... compile' invocation "
        "(found only loose substring matches, if any)."
    )
