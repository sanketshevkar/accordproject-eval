#!/bin/bash
set -euo pipefail

mkdir -p /app/src/generated

GEN_CMD="npx -y @accordproject/concerto-cli@4.2.0 compile --model /app/model.cto --target typescript --output /app/src/generated"

eval "$GEN_CMD"

node -e '
const fs = require("fs");
const pkgPath = "/app/package.json";
const pkg = JSON.parse(fs.readFileSync(pkgPath));
pkg.scripts = pkg.scripts || {};
pkg.scripts["generate:types"] = "npx -y @accordproject/concerto-cli@4.2.0 compile --model model.cto --target typescript --output src/generated";
fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2));
'

mkdir -p /logs/agent
cat > /logs/agent/trajectory.json <<'EOF'
{
  "schema_version": "ATIF-v1.8",
  "agent": { "name": "oracle", "version": "1.0.0" },
  "steps": [
    {
      "step_id": 1,
      "source": "agent",
      "message": "Generating TypeScript types from the model and wiring a generate:types npm script, per the concerto-codegen skill.",
      "tool_calls": [
        {
          "tool_call_id": "call_1",
          "function_name": "bash",
          "arguments": {
            "command": "npx @accordproject/concerto-cli compile --model /app/model.cto --target typescript --output /app/src/generated"
          }
        }
      ]
    }
  ]
}
EOF
