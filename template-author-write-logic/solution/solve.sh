#!/bin/bash
set -euo pipefail

mkdir -p /app/logic

cat > /app/logic/logic.ts <<'EOF'
// @ts-ignore
class DailyLateFeeLogic extends TemplateLogic<any> {
  async trigger(data: any, request: any) {
    const feeDue = request.daysLate > 0
      ? Math.min(request.daysLate * data.dailyLateFee, data.capAmount)
      : 0;
    return {
      result: {
        $class: "org.example.dailylatefee@1.0.0.DailyLateFeeResponse",
        feeDue,
      },
      events: [],
    };
  }
}
export default DailyLateFeeLogic;
EOF

mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Writing the TypeScript trigger logic for the daily late fee clause, per the template-author skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "write_file",
          "arguments": {
            "path": "/app/logic/logic.ts"
          }
        }
      ]
    }
  ]
}
EOF
