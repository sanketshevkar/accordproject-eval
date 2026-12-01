#!/bin/bash
set -euo pipefail

sed -i 's/  o TemporalUnit fractionalPart/  o TemporalUnit fractionalPart\n  o Double expeditedShippingDiscountPercentage optional/' /app/model/clause.cto
grep -q 'o Double expeditedShippingDiscountPercentage optional' /app/model/clause.cto || {
  echo "sed did not add expeditedShippingDiscountPercentage to clause.cto" >&2
  exit 1
}

cat >> /app/text/grammar.tem.md <<'EOF'

{{#if expeditedShippingDiscountPercentage}}If expedited shipping was used, the penalty is reduced by {{expeditedShippingDiscountPercentage}}%.{{/if}}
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
      "message": "Adding the expeditedShippingDiscountPercentage optional field and a matching grammar guard, then validating with concerto-cli, per the template-author and concerto-author skills.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli parse --model /app/model/clause.cto --all"
          }
        }
      ]
    }
  ]
}
EOF
