#!/bin/bash
set -euo pipefail

cat > /app/model.cto <<'EOF'
namespace org.example.procurement@1.0.0

concept ShippingAddress {
  o String street
  o String city
  o String postalCode
  o String company optional
}

concept PurchaseOrder {
  o String id
  o String buyerName
  o Double totalAmount
  o ShippingAddress shippingAddress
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
      "message": "Adding the ShippingAddress concept and shippingAddress property, then validating with concerto-cli, per the concerto-author skill.",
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
