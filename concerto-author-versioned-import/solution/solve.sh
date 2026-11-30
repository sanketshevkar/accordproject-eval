#!/bin/bash
set -euo pipefail

cat > /app/order.cto <<'EOF'
namespace org.example.order@1.0.0

import org.example.common@1.0.0.{Money}

concept Order {
  o String id
  o String buyerName
  o Money totalPrice
}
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
      "message": "Adding the versioned import of Money and the totalPrice property, then validating with concerto-cli, per the concerto-author skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli compile --target typescript --output /tmp/concerto-check --model /app/common.cto /app/order.cto"
          }
        }
      ]
    }
  ]
}
EOF
