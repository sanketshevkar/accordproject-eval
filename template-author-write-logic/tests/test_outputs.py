"""
Verifies /app/logic/logic.ts's trigger() computes the daily-late-fee formula
correctly. Runs it directly with tsx: stub the runtime-injected TemplateLogic
global, dynamically import logic.ts (dynamic import, not a static import,
so it runs after the stub is in place), call trigger, and check the result.
"""

import json
import subprocess
import tempfile
import os

LOGIC_PATH = "/app/logic/logic.ts"

RUNNER_TEMPLATE = r"""
(global as any).TemplateLogic = class TemplateLogic<T> {{
  async trigger(data: T, request: any): Promise<any> {{ return {{}}; }}
}};
(async () => {{
  const {{ default: LogicClass }} = await import("{logic_path}");
  const logic = new (LogicClass as any)();
  const result = await logic.trigger({data}, {request});
  console.log(JSON.stringify(result));
}})();
"""


def run_trigger(data: dict, request: dict) -> dict:
    script = RUNNER_TEMPLATE.format(
        logic_path=LOGIC_PATH,
        data=json.dumps(data),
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
        assert result.returncode == 0, f"Runner failed:\n{result.stdout}\n{result.stderr}"
        return json.loads(result.stdout.strip().splitlines()[-1])
    finally:
        os.unlink(runner_path)


MODEL = {"dailyLateFee": 10.0, "capAmount": 30.0}


def test_fee_under_cap():
    out = run_trigger(MODEL, {"daysLate": 2})
    assert out["result"]["feeDue"] == 20.0


def test_fee_capped():
    out = run_trigger(MODEL, {"daysLate": 5})
    assert out["result"]["feeDue"] == 30.0


def test_no_fee_when_on_time():
    out = run_trigger(MODEL, {"daysLate": 0})
    assert out["result"]["feeDue"] == 0


def test_no_fee_when_early():
    out = run_trigger(MODEL, {"daysLate": -3})
    assert out["result"]["feeDue"] == 0


def test_response_class_set():
    out = run_trigger(MODEL, {"daysLate": 1})
    assert out["result"]["$class"] == "org.example.dailylatefee@1.0.0.DailyLateFeeResponse"
