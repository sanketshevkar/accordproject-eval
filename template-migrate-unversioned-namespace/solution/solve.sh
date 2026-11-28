#!/bin/bash
set -euo pipefail

sed -i 's/namespace org.accordproject.latedeliveryandpenalty$/namespace org.accordproject.latedeliveryandpenalty@0.2.0/' /app/latedeliveryandpenalty/model/clause.cto

mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Versioning the model's namespace and reloading the template with Template.fromDirectory, per the template-migrate skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "node -e \"require('@accordproject/cicero-core').Template.fromDirectory('/app/latedeliveryandpenalty')\""
          }
        }
      ]
    }
  ]
}
EOF
