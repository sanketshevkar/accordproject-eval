#!/bin/bash
set -euo pipefail

mkdir -p /app/template/model /app/template/text

cat > /app/template/model/model.cto <<'EOF'
namespace org.example.flatfee@1.0.0

concept TemplateModel {
  o Double flatFee
}

transaction FlatFeeRequest {
  o Boolean isLate
}

transaction FlatFeeResponse {
  o Double feeDue
}
EOF

cat > /app/template/text/grammar.tem.md <<'EOF'
If delivery is late, the seller shall pay the buyer a flat fee of {{flatFee}} USD.
EOF

cat > /app/template/text/sample.json <<'EOF'
{
  "$class": "org.example.flatfee@1.0.0.TemplateModel",
  "flatFee": 250.0
}
EOF

cat > /app/template/package.json <<'EOF'
{
  "name": "flat-fee",
  "displayName": "Flat Fee",
  "version": "1.0.0",
  "description": "A sample flat fee clause.",
  "author": "Accord Project",
  "license": "Apache-2.0",
  "accordproject": {
    "template": "clause",
    "runtime": "typescript",
    "cicero": "^2.0.0"
  },
  "keywords": ["fee", "flat", "clause"]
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
      "message": "Scaffolding a new single-clause template: model, grammar, sample, and package.json, per the template-author and concerto-author skills.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli parse --model /app/template/model/model.cto"
          }
        }
      ]
    }
  ]
}
EOF
