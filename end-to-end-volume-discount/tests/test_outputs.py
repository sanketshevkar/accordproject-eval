"""
Verifies the full template built from the clause description:
1. Template.fromDirectory() loads it.
2. draft() renders the tier thresholds/discounts into the text.
3. trigger() picks the correct (highest-qualifying) tier across 4 branches:
   below tier1, tier1, tier2, tier3.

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


def load_sample_data() -> dict:
    with open(f"{TEMPLATE_DIR}/text/sample.json") as f:
        return json.load(f)


def test_draft_renders_tier_values():
    out = run_node(f"""
const {{ TemplateArchiveProcessor }} = require("@accordproject/template-engine");
const {{ Template }} = require("@accordproject/cicero-core");
const fs = require("fs");
(async () => {{
  try {{
    const template = await Template.fromDirectory("{TEMPLATE_DIR}", {{ offline: true }});
    const processor = new TemplateArchiveProcessor(template);
    const data = JSON.parse(fs.readFileSync("{TEMPLATE_DIR}/text/sample.json"));
    const draftText = await processor.draft(data, "markdown", {{}});
    console.log(JSON.stringify({{ ok: true, draft: draftText }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")
    assert out["ok"], f"draft() failed: {out.get('error')}"
    data = load_sample_data()
    for key in ("tier1Threshold", "tier2Threshold", "tier3Threshold"):
        assert str(data[key]) in out["draft"], f"{key} value not rendered in draft"


def trigger(order_volume: int, unit_price: float) -> dict:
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
    const request = {{
      $class: ns + ".VolumeDiscountRequest",
      orderVolume: {order_volume},
      unitPrice: {unit_price},
    }};
    const result = await processor.trigger(data, request);
    console.log(JSON.stringify({{ ok: true, result, data }}));
  }} catch (e) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
""")


def expected_discounted_price(data: dict, order_volume: int, unit_price: float) -> tuple:
    if order_volume >= data["tier3Threshold"]:
        pct = data["tier3DiscountPercentage"]
    elif order_volume >= data["tier2Threshold"]:
        pct = data["tier2DiscountPercentage"]
    elif order_volume >= data["tier1Threshold"]:
        pct = data["tier1DiscountPercentage"]
    else:
        pct = 0
    return pct, unit_price * order_volume * (1 - pct / 100.0)


def check_tier(order_volume: int):
    data = load_sample_data()
    unit_price = 10.0
    out = trigger(order_volume, unit_price)
    assert out["ok"], f"trigger() failed for orderVolume={order_volume}: {out.get('error')}"
    response = out["result"]["result"]
    expected_pct, expected_price = expected_discounted_price(data, order_volume, unit_price)
    assert response["discountPercentage"] == expected_pct, (
        f"orderVolume={order_volume}: expected discount {expected_pct}, got {response['discountPercentage']}"
    )
    assert abs(response["discountedPrice"] - expected_price) < 0.01, (
        f"orderVolume={order_volume}: expected price {expected_price}, got {response['discountedPrice']}"
    )


def test_below_tier1_no_discount():
    data = load_sample_data()
    check_tier(data["tier1Threshold"] - 1)


def test_tier1_discount():
    data = load_sample_data()
    check_tier(data["tier1Threshold"])


def test_tier2_discount():
    data = load_sample_data()
    check_tier(data["tier2Threshold"])


def test_tier3_discount():
    data = load_sample_data()
    check_tier(data["tier3Threshold"])
