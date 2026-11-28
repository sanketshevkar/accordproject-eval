#!/bin/bash
set -euo pipefail

mkdir -p /app/template/model /app/template/text /app/template/logic

cat > /app/template/package.json <<'EOF'
{
  "name": "flat-late-fee",
  "displayName": "Flat Late Fee",
  "version": "1.0.0",
  "description": "A flat fee for late delivery.",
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

cat > /app/template/model/model.cto <<'EOF'
namespace org.example.flatlatefee@1.0.0

import org.accordproject.contract@0.2.0.Clause from https://models.accordproject.org/accordproject/contract@0.2.0.cto
import org.accordproject.runtime@0.2.0.{Request,Response} from https://models.accordproject.org/accordproject/runtime@0.2.0.cto

transaction FlatLateFeeRequest extends Request {
  o Boolean isLate
}

transaction FlatLateFeeResponse extends Response {
  o Double feeDue
}

@template
asset TemplateModel extends Clause {
  o Double flatFee
}
EOF

cat > /app/template/text/grammar.tem.md <<'EOF'
If delivery is late, the Contractor shall pay the Client a flat fee of {{flatFee}} USD.
EOF

cat > /app/template/text/sample.json <<'EOF'
{
  "$class": "org.example.flatlatefee@1.0.0.TemplateModel",
  "flatFee": 250.0,
  "clauseId": "test-id",
  "$identifier": "test-id"
}
EOF

cat > /app/template/logic/logic.ts <<'EOF'
// @ts-ignore
class FlatLateFeeLogic extends TemplateLogic<any> {
  async trigger(data: any, request: any) {
    const feeDue = request.isLate ? data.flatFee : 0;
    return {
      result: {
        $class: "org.example.flatlatefee@1.0.0.FlatLateFeeResponse",
        $timestamp: new Date(),
        feeDue,
      },
      events: [],
    };
  }
}
export default FlatLateFeeLogic;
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
      "message": "Building the full flat-late-fee template (model, grammar, sample, logic) from the clause description, per the template-author skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "node -e \"require('@accordproject/cicero-core').Template.fromDirectory('/app/template')\""
          }
        }
      ]
    }
  ]
}
EOF
