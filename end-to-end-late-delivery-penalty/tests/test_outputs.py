"""
Verifies the full template built from the clause description:
1. Template.fromDirectory() loads it.
2. draft() renders the penalty/cap percentages into the text.
3. trigger() matches the real formula: force-majeure short-circuit,
   capped pro-rata penalty with one emitted event, throws on a future date.

Before any of that, seeds the model's remote imports (org.accordproject.contract,
runtime, time) from a committed local cache so Template.fromDirectory() doesn't
depend on a live fetch to models.accordproject.org during grading.
"""

import glob
import json
import os
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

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


def draft():
    return run_node(f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/text/sample.json"));
    const draftText = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft: draftText, data }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")


def test_draft_renders_percentages():
    out = draft()
    assert out["ok"], f"draft() failed: {out.get('error')}"
    data = out["data"]
    assert str(data["penaltyPercentage"]) in out["draft"] or f"{data['penaltyPercentage']}" in out["draft"]
    assert str(data["capPercentage"]) in out["draft"]


def trigger(request_overrides: dict) -> dict:
    request_class = "Request"
    return run_node(f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/text/sample.json"));
    const modelCto = fs.readFileSync("{TEMPLATE_DIR}/model/model.cto", "utf8");
    const nsMatch = modelCto.match(/^namespace (\\S+)/m);
    const ns = nsMatch[1];
    const request = Object.assign(
      {{ $class: ns + ".LateDeliveryAndPenaltyRequest" }},
      {json.dumps(request_overrides)}
    );
    const result = await processor.trigger(data, request);
    console.log(JSON.stringify({{ ok: true, result }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")


def iso_days_ago(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def test_force_majeure_short_circuits():
    out = trigger({
        "forceMajeure": True,
        "agreedDelivery": iso_days_ago(14),
        "goodsValue": 1000,
    })
    assert out["ok"], f"trigger() failed: {out.get('error')}"
    response = out["result"]["result"]
    assert response["penalty"] == 0
    assert response["buyerMayTerminate"] is True


def test_penalty_calculated_and_capped():
    out = trigger({
        "forceMajeure": False,
        "agreedDelivery": iso_days_ago(14),
        "goodsValue": 1000,
    })
    assert out["ok"], f"trigger() failed: {out.get('error')}"
    response = out["result"]["result"]
    assert response["penalty"] > 0
    assert response["penalty"] <= 550  # capPercentage (55%) * goodsValue (1000)
    assert len(out["result"]["events"]) == 1


def test_throws_on_future_delivery_date():
    future = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    out = trigger({
        "forceMajeure": False,
        "agreedDelivery": future,
        "goodsValue": 1000,
    })
    assert not out["ok"], "Expected trigger() to throw for a future agreedDelivery date"
