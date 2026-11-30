"""
Verifies the Ergo -> TypeScript migration against the real checklist:
1. package.json updated (runtime, cicero range, template type, cucumber removed).
2. model/clause.cto: versioned namespace, TemplateModel extends Clause with
   @template, an event declaration exists.
3. logic/logic.ts computes the same results as the original Ergo formula,
   run directly via tsx (stub TemplateLogic, dynamic import, call trigger).
4. request.json $class updated to the versioned namespace.
5. Legacy files (logic.ergo, test/*.feature, .cucumber.js) removed.
"""

import json
import os
import re
import subprocess
import tempfile

T = "/app/latedeliveryandpenalty"


def test_package_json_updated():
    with open(f"{T}/package.json") as f:
        pkg = json.load(f)
    ap = pkg["accordproject"]
    assert ap.get("runtime") == "typescript"
    assert re.match(r"^\^0\.25", ap.get("cicero", "")), f"cicero range not 0.25: {ap.get('cicero')}"
    assert ap.get("template") == "clause", (
        f"accordproject.template must be 'clause' since TemplateModel extends Clause, got {ap.get('template')!r}"
    )
    assert "cucumber" not in pkg.get("devDependencies", {})
    assert "cucumber-js" not in json.dumps(pkg.get("scripts", {}))


def parse_model():
    result = subprocess.run(
        [
            "npx", "-y", "@accordproject/concerto-cli@4.2.0",
            "parse", "--model", f"{T}/model/clause.cto", "--all",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, f"model parse failed:\n{result.stdout}\n{result.stderr}"
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_model_namespace_versioned():
    metamodel = parse_model()
    namespaces = [m["namespace"] for m in metamodel["models"]]
    assert any(re.match(r"^io\.clause\.latedeliveryandpenalty@\d+\.\d+\.\d+$", ns) for ns in namespaces), (
        f"No properly versioned io.clause.latedeliveryandpenalty namespace found: {namespaces}"
    )


def test_template_model_extends_clause_with_template_decorator():
    metamodel = parse_model()
    decl = None
    for model in metamodel["models"]:
        for d in model.get("declarations", []):
            if d.get("name") == "TemplateModel":
                decl = d
    assert decl is not None, "TemplateModel declaration not found"
    assert decl.get("superType", {}).get("name") == "Clause", "TemplateModel does not extend Clause"
    decorator_names = [dec.get("name") for dec in decl.get("decorators", [])]
    assert "template" in decorator_names, "TemplateModel is missing the @template decorator"


def test_manifest_template_type_matches_model_supertype():
    # Cicero decides contract-vs-clause from accordproject.template; it must agree
    # with the supertype of the @template declaration or Template.fromDirectory
    # can reject the pair ("No concrete extending type for ...").
    with open(f"{T}/package.json") as f:
        declared = json.load(f)["accordproject"]["template"]
    supertype = None
    for model in parse_model()["models"]:
        for d in model.get("declarations", []):
            if d.get("name") == "TemplateModel":
                supertype = d.get("superType", {}).get("name")
    assert supertype is not None, "TemplateModel has no supertype"
    assert declared == supertype.lower(), (
        f"package.json template={declared!r} but TemplateModel extends {supertype}"
    )


def test_event_declaration_exists():
    metamodel = parse_model()
    event_decls = [
        d for model in metamodel["models"]
        for d in model.get("declarations", [])
        if d.get("$class", "").endswith("EventDeclaration")
    ]
    assert event_decls, "No event declaration found in the migrated model"


RUNNER_TEMPLATE = r"""
(global as any).TemplateLogic = class TemplateLogic<T> {{
  async trigger(data: T, request: any): Promise<any> {{ return {{}}; }}
}};
(async () => {{
  const {{ default: LogicClass }} = await import("{logic_path}");
  const logic = new (LogicClass as any)();
  try {{
    const result = await logic.trigger({data}, {request});
    console.log(JSON.stringify({{ ok: true, result }}));
  }} catch (e: any) {{
    console.log(JSON.stringify({{ ok: false, error: e.message }}));
  }}
}})();
"""

MODEL = {
    "forceMajeure": True,
    "penaltyDuration": {"amount": 7, "unit": "days"},
    "penaltyPercentage": 10.5,
    "capPercentage": 55,
    "termination": {"amount": 60, "unit": "days"},
    "fractionalPart": "days",
    "buyer": "Alice",
    "seller": "Bob",
}


def run_trigger(model: dict, request: dict) -> dict:
    script = RUNNER_TEMPLATE.format(
        logic_path=f"{T}/logic/logic.ts",
        data=json.dumps(model),
        request=json.dumps(request),
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".ts", delete=False, dir="/app") as f:
        f.write(script)
        runner_path = f.name
    try:
        result = subprocess.run(
            ["npx", "tsx", runner_path],
            capture_output=True,
            text=True,
            cwd="/app",
            timeout=60,
        )
        assert result.returncode == 0, f"Runner crashed:\n{result.stdout}\n{result.stderr}"
        return json.loads(result.stdout.strip().splitlines()[-1])
    finally:
        os.unlink(runner_path)


def iso_days_ago(days: int) -> str:
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def test_force_majeure_short_circuits():
    out = run_trigger(MODEL, {
        "forceMajeure": True,
        "agreedDelivery": iso_days_ago(14),
        "goodsValue": 1000,
    })
    assert out["ok"], out.get("error")
    response = out["result"]["result"]
    assert response["penalty"] == 0
    assert response["buyerMayTerminate"] is True


def test_penalty_calculated_without_force_majeure():
    out = run_trigger(MODEL, {
        "forceMajeure": False,
        "agreedDelivery": iso_days_ago(14),
        "goodsValue": 1000,
    })
    assert out["ok"], out.get("error")
    assert out["result"]["result"]["penalty"] > 0
    assert len(out["result"]["events"]) == 1


def test_throws_if_delivery_date_in_future():
    from datetime import datetime, timedelta, timezone
    future = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
    out = run_trigger(MODEL, {
        "forceMajeure": False,
        "agreedDelivery": future,
        "goodsValue": 1000,
    })
    assert not out["ok"], "Expected trigger() to throw for a future agreedDelivery date"


def test_request_json_class_updated():
    with open(f"{T}/request.json") as f:
        req = json.load(f)
    assert re.match(
        r"^io\.clause\.latedeliveryandpenalty@\d+\.\d+\.\d+\.LateDeliveryAndPenaltyRequest$",
        req["$class"],
    ), f"request.json $class not updated: {req['$class']}"


def test_legacy_files_removed():
    assert not os.path.exists(f"{T}/logic/logic.ergo")
    assert not os.path.exists(f"{T}/.cucumber.js")
    if os.path.exists(f"{T}/test"):
        feature_files = [f for f in os.listdir(f"{T}/test") if f.endswith(".feature")]
        assert not feature_files, f"Cucumber feature files still present: {feature_files}"
