"""
Verifies the task outputs by loading /app/model.cto with concerto-core and
introspecting the model structure (not a text diff, since many valid ways
to write the same model exist):
1. The model parses and validates.
2. ShippingAddress exists with the right required/optional fields.
3. PurchaseOrder has a required shippingAddress field of the right type.
4. PurchaseOrder's pre-existing fields are untouched.
5. The agent's trajectory shows it actually ran a semantic concerto-cli check (compile or validate; parse is syntax-only).
"""

import json
import os
import re
import subprocess

TRAJECTORY_PATH = "/logs/agent/trajectory.json"

INTROSPECT_SCRIPT = r"""
const { ModelManager } = require("@accordproject/concerto-core");
const fs = require("fs");
try {
  const mm = new ModelManager();
  mm.addCTOModel(fs.readFileSync("/app/model.cto", "utf8"), "/app/model.cto");
  mm.validateModelFiles();
  const ns = "org.example.procurement@1.0.0";
  const sa = mm.getType(ns + ".ShippingAddress");
  const po = mm.getType(ns + ".PurchaseOrder");
  const field = po.getProperty("shippingAddress");
  const propInfo = (p) => ({ name: p.getName(), type: p.getType(), optional: p.isOptional() });
  console.log(JSON.stringify({
    ok: true,
    shippingAddressProps: sa.getProperties().map(propInfo),
    purchaseOrderField: field ? propInfo(field) : null,
    purchaseOrderProps: po.getProperties().map(propInfo),
  }));
} catch (e) {
  console.log(JSON.stringify({ ok: false, error: e.message }));
}
"""


def run_introspection():
    result = subprocess.run(
        ["node", "-e", INTROSPECT_SCRIPT],
        capture_output=True,
        text=True,
        cwd="/app",
        timeout=60,
    )
    return json.loads(result.stdout)


def test_model_parses_and_validates():
    info = run_introspection()
    assert info["ok"], f"Model failed to load: {info.get('error')}"


def test_shipping_address_concept_shape():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["shippingAddressProps"]}

    for required_field in ("street", "city", "postalCode"):
        assert required_field in props, f"ShippingAddress missing {required_field}"
        assert props[required_field]["type"] == "String"
        assert props[required_field]["optional"] is False

    assert "company" in props, "ShippingAddress missing optional company field"
    assert props["company"]["type"] == "String"
    assert props["company"]["optional"] is True


def test_purchase_order_shipping_address_field():
    info = run_introspection()
    assert info["ok"]
    field = info["purchaseOrderField"]
    assert field is not None, "PurchaseOrder is missing a shippingAddress property"
    assert field["type"] == "ShippingAddress"
    assert field["optional"] is False


def test_purchase_order_existing_fields_untouched():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["purchaseOrderProps"]}

    assert props["id"]["type"] == "String" and props["id"]["optional"] is False
    assert props["buyerName"]["type"] == "String" and props["buyerName"]["optional"] is False
    assert props["totalAmount"]["type"] == "Double" and props["totalAmount"]["optional"] is False


def test_used_concerto_cli_to_check_model():
    if not os.path.exists(TRAJECTORY_PATH):
        raise AssertionError(f"No trajectory file found at {TRAJECTORY_PATH}.")

    with open(TRAJECTORY_PATH) as f:
        trajectory = json.load(f)

    for step in trajectory.get("steps", []):
        for tool_call in step.get("tool_calls") or []:
            command = tool_call.get("arguments", {}).get("command", "")
            if re.search(
                r"concerto-cli(?:@[\w.\-]+)?\s+(?:[\w-]+\s+)*(?:compile|validate)\b", command
            ):
                return

    raise AssertionError(
        f"No tool call in {TRAJECTORY_PATH} ran a real 'concerto-cli ... compile|validate' invocation "
        "(found only loose substring matches, if any)."
    )
