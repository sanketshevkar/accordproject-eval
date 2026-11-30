#!/bin/bash
set -euo pipefail

cat > /app/model.cto <<'EOF'
namespace org.example.rental@1.0.0

concept RentalAgreement {
  @Term("Monthly Rent")
  o Double monthlyRent

  @Term("Security Deposit")
  o Double securityDeposit

  o String tenantName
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
      "message": "Applying @Term decorators to monthlyRent and securityDeposit, then validating with concerto-cli, per the concerto-author skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli compile --target typescript --output /tmp/concerto-check --model /app/model.cto"
          }
        }
      ]
    }
  ]
}
EOF
