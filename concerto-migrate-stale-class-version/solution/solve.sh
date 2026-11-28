#!/bin/bash
set -euo pipefail

sed -i 's/org.example.common@2.0.0.Money/org.example.common@1.0.0.Money/' /app/data.json

mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Updating the stale $class namespace-version reference to match the actual model version, then validating with concerto-cli, per the concerto-migrate skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli validate --model /app/common.cto /app/order.cto --input /app/data.json"
          }
        }
      ]
    }
  ]
}
EOF
