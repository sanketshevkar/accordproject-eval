#!/bin/bash
set -euo pipefail

mkdir -p /app/schemas
npx -y @accordproject/concerto-cli@4.2.0 compile --model /app/model.cto --target jsonschema --output /app/schemas

mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Generating JSON Schema from the model, per the concerto-codegen skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli compile --model /app/model.cto --target jsonschema --output /app/schemas"
          }
        }
      ]
    }
  ]
}
EOF
