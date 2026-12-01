"""
Verifies the Ergo -> TypeScript migration against the real checklist:
1. package.json updated (runtime, cicero range, template type, cucumber removed).
2. model/clause.cto: versioned namespace, TemplateModel extends Clause with
   @template, an event declaration exists.
3. logic/logic.ts computes the same results as the original Ergo formula,
   run directly via tsx (stub TemplateLogic, dynamic import, call trigger),
   including Ergo's whole-day truncation at duration boundaries and every
   TemporalUnit (seconds, minutes, hours, days, weeks).
4. request.json $class updated to the versioned namespace.
5. Legacy files (logic.ergo, test/*.feature, .cucumber.js) removed.
"""

import json
import os
import re
import subprocess
import time
import tempfile

import pytest

def _run_npx_with_retry(args, **kwargs):
    """Retries an npx invocation up to 3 times on a nonzero exit code, since a
    transient network failure fetching the package looks identical to any
    other subprocess failure here."""
    attempt = None
    for _ in range(3):
        attempt = subprocess.run(args, **kwargs)
        if attempt.returncode == 0:
            return attempt
        time.sleep(2)
    return attempt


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
    result = _run_npx_with_retry(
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
{freeze}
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


FREEZE_TEMPLATE = """
const RealDate = Date;
const FIXED_NOW = new RealDate("{now}").getTime();
class FrozenDate extends RealDate {{
  constructor(...args: any[]) {{
    if (args.length === 0) {{ super(FIXED_NOW); }} else {{ super(...(args as [any])); }}
  }}
  static now() {{ return FIXED_NOW; }}
}}
(global as any).Date = FrozenDate;
"""


def run_trigger(model: dict, request: dict, now: str | None = None) -> dict:
    # `now` freezes the clock inside the runner so boundary cases are exact.
    script = RUNNER_TEMPLATE.format(
        freeze=FREEZE_TEMPLATE.format(now=now) if now else "",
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


NOW = "2026-06-01T12:00:00.000Z"
DAY = 24 * 60 * 60


def agreed_ago(seconds: float) -> str:
    from datetime import datetime, timedelta
    now = datetime.fromisoformat(NOW.replace("Z", "+00:00"))
    return (now - timedelta(seconds=seconds)).isoformat()


def terminate_at(termination: dict, late_seconds: float) -> bool:
    model = {**MODEL, "forceMajeure": False, "termination": termination}
    out = run_trigger(model, {
        "forceMajeure": False,
        "agreedDelivery": agreed_ago(late_seconds),
        "goodsValue": 1000,
    }, now=NOW)
    assert out["ok"], out.get("error")
    return out["result"]["result"]["buyerMayTerminate"]


def test_termination_threshold_truncates_to_whole_days_like_ergo():
    # Ergo's diffDurationAs(..., days) truncates, so 60 days + 2 seconds is still
    # 60 whole days, which is NOT > 60 -- unlike raw millisecond division.
    days60 = {"amount": 60, "unit": "days"}
    assert terminate_at(days60, 60 * DAY + 2) is False
    assert terminate_at(days60, 60 * DAY) is False
    assert terminate_at(days60, 61 * DAY) is True
    assert terminate_at(days60, 61 * DAY - 1) is False


def test_penalty_uses_whole_days_like_ergo():
    # 14.9 days late counts as 14 whole days: 14/7 = 2 -> 2 * 10.5% * 1000 = 210.
    model = {**MODEL, "forceMajeure": False}
    for late in (14 * DAY, int(14.9 * DAY)):
        out = run_trigger(model, {
            "forceMajeure": False,
            "agreedDelivery": agreed_ago(late),
            "goodsValue": 1000,
        }, now=NOW)
        assert out["ok"], out.get("error")
        assert out["result"]["result"]["penalty"] == pytest.approx(210.0)
        assert out["result"]["events"][0]["amount"] == pytest.approx(210.0)


def test_penalty_is_capped():
    model = {**MODEL, "forceMajeure": False}
    out = run_trigger(model, {
        "forceMajeure": False,
        "agreedDelivery": agreed_ago(70 * DAY),
        "goodsValue": 1000,
    }, now=NOW)
    assert out["ok"], out.get("error")
    assert out["result"]["result"]["penalty"] == pytest.approx(550.0)


@pytest.mark.parametrize("duration", [
    {"amount": 7, "unit": "days"},
    {"amount": 1, "unit": "weeks"},
    {"amount": 168, "unit": "hours"},
    {"amount": 10080, "unit": "minutes"},
    {"amount": 604800, "unit": "seconds"},
])
def test_penalty_duration_supports_every_temporal_unit(duration):
    # All of these are 7 days, so 14 days late must give the same 210 penalty.
    model = {**MODEL, "forceMajeure": False, "penaltyDuration": duration}
    out = run_trigger(model, {
        "forceMajeure": False,
        "agreedDelivery": agreed_ago(14 * DAY),
        "goodsValue": 1000,
    }, now=NOW)
    assert out["ok"], f"{duration}: {out.get('error')}"
    assert out["result"]["result"]["penalty"] == pytest.approx(210.0)


@pytest.mark.parametrize("termination", [
    {"amount": 2, "unit": "days"},
    {"amount": 48, "unit": "hours"},
    {"amount": 2880, "unit": "minutes"},
    {"amount": 172800, "unit": "seconds"},
])
def test_termination_supports_every_temporal_unit(termination):
    # All of these are 2 days: 3 days late may terminate, exactly 2 days late may not.
    assert terminate_at(termination, 3 * DAY) is True
    assert terminate_at(termination, 2 * DAY) is False


def test_termination_in_weeks():
    two_weeks = {"amount": 2, "unit": "weeks"}
    assert terminate_at(two_weeks, 15 * DAY) is True
    assert terminate_at(two_weeks, 14 * DAY) is False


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
