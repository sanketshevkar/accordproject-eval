"""
Verifies the task outputs:
1. Template.fromDirectory() no longer throws.
2. The namespace is properly versioned.
3. draft() still works end-to-end against the real sample data (confirms the
   fix didn't just silence the error while breaking something else), and
   renders the buyer/seller names rather than raw resource URIs.
4. Nothing else in clause.cto changed.
"""

import json
import re
import subprocess

TEMPLATE_DIR = "/app/latedeliveryandpenalty"
MODEL_PATH = f"{TEMPLATE_DIR}/model/clause.cto"

EXPECTED_SUBSTRINGS = [
    "import org.accordproject.contract@0.2.0.Clause",
    "import org.accordproject.runtime@0.2.0.{Request,Response}",
    "import org.accordproject.time@0.3.0.{Duration,TemporalUnit}",
    "import org.accordproject.money@0.3.0.MonetaryAmount",
    "transaction LateDeliveryAndPenaltyRequest extends Request",
    "transaction LateDeliveryAndPenaltyResponse extends Response",
    "event PaymentObligationEvent",
    "@template",
    "asset TemplateModel extends Clause",
    "o Duration penaltyDuration",
    "o Double penaltyPercentage",
    "o Double capPercentage",
    "o Duration termination",
    "o TemporalUnit fractionalPart",
]


def test_namespace_is_versioned():
    with open(MODEL_PATH) as f:
        first_line = f.readline().strip()
    assert re.match(r"^namespace org\.accordproject\.latedeliveryandpenalty@\d+\.\d+\.\d+$", first_line), (
        f"Namespace still unversioned or malformed: {first_line}"
    )


def test_rest_of_model_unchanged():
    with open(MODEL_PATH) as f:
        content = f.read()
    for substring in EXPECTED_SUBSTRINGS:
        assert substring in content, f"Expected content missing after fix: {substring!r}"


def test_template_loads():
    script = f"""
const {{ Template }} = require("@accordproject/cicero-core");
(async () => {{
  try {{
    await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    console.log(JSON.stringify({{ ok: true }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, cwd="/app", timeout=60)
    out = json.loads(result.stdout.strip().splitlines()[-1])
    assert out["ok"], f"Template.fromDirectory still fails: {out.get('error')}"


def test_draft_still_works():
    script = f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/sample.json"));
    const draft = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, cwd="/app", timeout=60)
    out = json.loads(result.stdout.strip().splitlines()[-1])
    assert out["ok"], f"draft() fails after the fix: {out.get('error')}"
    assert "10.5%" in out["draft"]
    # buyer/seller are plain String fields; the draft must render the names,
    # not raw Party resource URIs left over from an older model version.
    assert "resource:" not in out["draft"], f"draft embeds a raw resource URI:\n{out['draft']}"
    assert "Dan (the Seller)" in out["draft"]
    assert "Steve (the Buyer)" in out["draft"]
