"""
Verifies the full template built from the clause description:
1. Template.fromDirectory() loads it.
2. draft() renders the flatFee value into the text.
3. trigger() computes feeDue correctly for both isLate=true and isLate=false.

Before any of that, seeds the model's remote imports (org.accordproject.contract,
runtime) from a committed local cache so Template.fromDirectory() doesn't depend
on a live fetch to models.accordproject.org during grading.
"""

import glob
import json
import os
import shutil
import subprocess

TEMPLATE_DIR = "/app/template"
MODEL_CACHE_DIR = "/tests/model-cache"


def _seed_model_cache():
    os.makedirs(f"{TEMPLATE_DIR}/model", exist_ok=True)
    for cache_file in glob.glob(f"{MODEL_CACHE_DIR}/*.cto"):
        shutil.copy(cache_file, f"{TEMPLATE_DIR}/model/{os.path.basename(cache_file)}")


_seed_model_cache()


def run_node(script: str) -> dict:
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, cwd="/app", timeout=60)
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_template_loads():
    out = run_node(f"""
const {{ Template }} = require("@accordproject/cicero-core");
(async () => {{
  try {{
    await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    console.log(JSON.stringify({{ ok: true }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")
    assert out["ok"], f"Template failed to load: {out.get('error')}"


def test_draft_renders_flat_fee():
    out = run_node(f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/text/sample.json"));
    const draft = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft, flatFee: data.flatFee }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")
    assert out["ok"], f"draft() failed: {out.get('error')}"
    assert str(out["flatFee"]) in out["draft"] or f"{out['flatFee']:.1f}" in out["draft"], (
        f"Drafted text doesn't contain the flatFee value: {out['draft']!r}"
    )


def trigger(is_late: bool) -> dict:
    return run_node(f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/text/sample.json"));
    const request = {{
      $class: "org.example.flatlatefee@1.0.0.FlatLateFeeRequest",
      isLate: {str(is_late).lower()},
    }};
    const result = await processor.trigger(data, request);
    console.log(JSON.stringify({{ ok: true, result, flatFee: data.flatFee }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")


def test_trigger_fee_due_when_late():
    out = trigger(True)
    assert out["ok"], f"trigger() failed: {out.get('error')}"
    assert out["result"]["result"]["feeDue"] == out["flatFee"]


def test_trigger_no_fee_when_on_time():
    out = trigger(False)
    assert out["ok"], f"trigger() failed: {out.get('error')}"
    assert out["result"]["result"]["feeDue"] == 0
