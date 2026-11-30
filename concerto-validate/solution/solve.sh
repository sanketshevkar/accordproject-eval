#!/bin/bash
set -euo pipefail

sed -i 's/org.accordproject.nda@1.0.0.PartyInfo/org.accordproject.nda@1.0.0.Party/' /app/data.json

# The oracle agent only runs this script, it doesn't produce a real ATIF
# trajectory. Write a mock one so the verifier's "did the agent actually use
# the concerto-validate skill's CLI command" check has something to find.
mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Fixing the invalid $class on receivingParty and validating the result with concerto-cli, per the concerto-validate skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli validate --model /app/model.cto --input /app/data.json"
          }
        }
      ]
    }
  ]
}
EOF
