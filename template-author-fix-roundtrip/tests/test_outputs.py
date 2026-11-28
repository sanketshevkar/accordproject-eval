"""
Verifies the task outputs:
1. Template.fromDirectory + TemplateArchiveProcessor.draft() succeed against
   the real template (this is the actual draft() call, not a text/structural
   proxy -- the original bug produces a genuine runtime error here).
2. The drafted text contains the real penalty percentage value, confirming
   the fix renders the correct variable, not just any variable.
3. model/clause.cto and sample.json were not modified.
"""

import json
import subprocess

TEMPLATE_DIR = "/app/latedeliveryandpenalty"

DRAFT_SCRIPT = f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}");
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/sample.json"));
    const draft = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
"""


def run_draft():
    result = subprocess.run(
        ["node", "-e", DRAFT_SCRIPT],
        capture_output=True,
        text=True,
        cwd="/app",
        timeout=60,
    )
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_draft_succeeds():
    info = run_draft()
    assert info["ok"], f"draft() still fails: {info.get('error')}"


def test_draft_renders_correct_penalty_percentage():
    info = run_draft()
    assert info["ok"]
    assert "10.5%" in info["draft"], (
        "Drafted text doesn't contain the real penaltyPercentage value (10.5%) -- "
        "the grammar may reference the wrong variable."
    )


def test_model_and_data_not_modified():
    with open(f"{TEMPLATE_DIR}/model/clause.cto") as f:
        model_content = f.read()
    assert "penaltyPercentage" in model_content
    assert "penaltyPercentaje" not in model_content

    with open(f"{TEMPLATE_DIR}/sample.json") as f:
        sample = json.load(f)
    assert sample["penaltyPercentage"] == 10.5
