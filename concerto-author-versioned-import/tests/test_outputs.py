"""
Verifies the task outputs by loading both models with concerto-core and
introspecting the Order concept:
1. Both models parse and validate together (import resolves).
2. Order.totalPrice exists, required, and resolves to org.example.common@1.0.0.Money.
3. Order's pre-existing fields are untouched.
4. common.cto was not modified.
5. The agent's trajectory shows it actually ran a semantic concerto-cli check (compile or validate; parse is syntax-only).
"""

import json
import os
import re
import subprocess

COMMON_PATH = "/app/common.cto"
ORDER_PATH = "/app/order.cto"
TRAJECTORY_PATH = "/logs/agent/trajectory.json"

ORIGINAL_COMMON_CTO = """namespace org.example.common@1.0.0

concept Money {
  o String currencyCode
  o Double amount
}
"""

INTROSPECT_SCRIPT = r"""
const { ModelManager } = require("@accordproject/concerto-core");
const fs = require("fs");
try {
  const mm = new ModelManager();
  mm.addCTOModel(fs.readFileSync("/app/common.cto", "utf8"), "/app/common.cto");
  mm.addCTOModel(fs.readFileSync("/app/order.cto", "utf8"), "/app/order.cto");
  mm.validateModelFiles();
  const order = mm.getType("org.example.order@1.0.0.Order");
  const propInfo = (p) => ({
    name: p.getName(),
    type: p.getType(),
    fqn: p.getFullyQualifiedTypeName ? p.getFullyQualifiedTypeName() : null,
    optional: p.isOptional(),
  });
  console.log(JSON.stringify({
    ok: true,
    props: order.getProperties().map(propInfo),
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


def test_models_parse_and_import_resolves():
    info = run_introspection()
    assert info["ok"], f"Models failed to load: {info.get('error')}"


def test_total_price_field():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}

    assert "totalPrice" in props, "Order is missing a totalPrice property"
    field = props["totalPrice"]
    assert field["fqn"] == "org.example.common@1.0.0.Money", (
        f"totalPrice should resolve to org.example.common@1.0.0.Money, got {field['fqn']}"
    )
    assert field["optional"] is False


def test_existing_order_fields_untouched():
    info = run_introspection()
    assert info["ok"]
    props = {p["name"]: p for p in info["props"]}

    assert props["id"]["type"] == "String" and props["id"]["optional"] is False
    assert props["buyerName"]["type"] == "String" and props["buyerName"]["optional"] is False


def test_common_cto_not_modified():
    with open(COMMON_PATH) as f:
        content = f.read()
    assert content == ORIGINAL_COMMON_CTO, "common.cto should not have been modified"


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
