"""
Verifies the task outputs:
1. Template.fromDirectory + TemplateArchiveProcessor.draft() succeed against
   the real template (this is the actual draft() call, not a text/structural
   proxy -- the original bug produces a genuine runtime error here).
2. The drafted text contains the real penalty percentage value, confirming
   the fix renders the correct variable, not just any variable.
3. A SECOND draft() call, with penaltyPercentage changed to an arbitrary
   other value, renders that new value -- proving the grammar actually binds
   the live model variable rather than a literal hardcoded "10.5%" string
   (e.g. an agent deleting {{penaltyPercentage}} and typing "10.5%" by hand
   would pass check #2 but fail this one).
4. text/grammar.tem.md itself still references {{penaltyPercentage}} as a
   template variable (not a hardcoded literal).
5. model/clause.cto and sample.json were not modified.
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
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/sample.json"));
    data.penaltyPercentage = process.argv[1] !== undefined ? Number(process.argv[1]) : data.penaltyPercentage;
    const draft = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
"""


def run_draft(penalty_percentage=None):
    args = ["node", "-e", DRAFT_SCRIPT]
    if penalty_percentage is not None:
        args.append(str(penalty_percentage))
    result = subprocess.run(
        args,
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


def test_draft_renders_live_binding_not_hardcoded_value():
    info = run_draft(penalty_percentage=23.7)
    assert info["ok"], f"draft() failed with a different penaltyPercentage: {info.get('error')}"
    assert "23.7%" in info["draft"], (
        "Drafted text doesn't reflect a changed penaltyPercentage value -- the "
        "grammar is likely rendering a hardcoded literal (e.g. \"10.5%\") instead "
        "of actually binding the model's penaltyPercentage variable."
    )
    assert "10.5%" not in info["draft"], (
        "Drafted text still contains the old hardcoded 10.5% value even after "
        "penaltyPercentage was changed -- the grammar is not bound to the variable."
    )


def test_grammar_still_references_penalty_percentage_variable():
    with open(f"{TEMPLATE_DIR}/text/grammar.tem.md") as f:
        grammar = f.read()
    assert "{{penaltyPercentage}}" in grammar, (
        "text/grammar.tem.md no longer references {{penaltyPercentage}} as a "
        "template variable -- it may have been replaced with a hardcoded literal."
    )


def test_model_and_data_not_modified():
    with open(f"{TEMPLATE_DIR}/model/clause.cto") as f:
        model_content = f.read()
    assert "penaltyPercentage" in model_content
    assert "penaltyPercentaje" not in model_content

    with open(f"{TEMPLATE_DIR}/sample.json") as f:
        sample = json.load(f)
    assert sample["penaltyPercentage"] == 10.5
