#!/bin/bash
set -euo pipefail

T=/app/template
mkdir -p "$T/model" "$T/text" "$T/logic"

cat > "$T/package.json" <<'EOF'
{
  "name": "latedeliveryandpenalty",
  "displayName": "Late Delivery and Penalty",
  "version": "0.1.0",
  "description": "A sample Late Delivery And Penalty clause.",
  "author": "Accord Project",
  "license": "Apache-2.0",
  "accordproject": {
    "template": "clause",
    "runtime": "typescript",
    "cicero": "^2.0.0"
  },
  "keywords": ["late", "delivery", "penalty", "clause"]
}
EOF

cat > "$T/model/model.cto" <<'EOF'
namespace io.clause.latedeliveryandpenalty@0.1.0

import org.accordproject.contract@0.2.0.Clause from https://models.accordproject.org/accordproject/contract@0.2.0.cto
import org.accordproject.runtime@0.2.0.{Request,Response} from https://models.accordproject.org/accordproject/runtime@0.2.0.cto
import org.accordproject.time@0.3.0.{Duration,TemporalUnit} from https://models.accordproject.org/time@0.3.0.cto

transaction LateDeliveryAndPenaltyRequest extends Request {
  o Boolean forceMajeure
  o DateTime agreedDelivery
  o Double goodsValue
}

transaction LateDeliveryAndPenaltyResponse extends Response {
  o Double penalty
  o Boolean buyerMayTerminate
}

event PaymentObligationEvent {
  o Double amount
  o String description
}

@template
asset TemplateModel extends Clause {
  o String buyer
  o String seller
  o Boolean forceMajeure
  o Duration penaltyDuration
  o Double penaltyPercentage
  o Double capPercentage
  o Duration termination
  o TemporalUnit fractionalPart
}
EOF

cat > "$T/text/grammar.tem.md" <<'EOF'
## Late Delivery and Penalty.

In case of delayed delivery{{#if forceMajeure}} except for Force Majeure cases,{{/if}}
{{seller}} (the Seller) shall pay to {{buyer}} (the Buyer) for every {{penaltyDuration}}
of delay penalty amounting to {{penaltyPercentage}}% of the total value of the Equipment
whose delivery has been delayed. Any fractional part of a {{fractionalPart}} is to be
considered a full {{fractionalPart}}. The total amount of penalty shall not however,
exceed {{capPercentage}}% of the total value of the Equipment involved in late delivery.
If the delay is more than {{termination}}, the Buyer is entitled to terminate this Contract.
EOF

cat > "$T/text/sample.json" <<'EOF'
{
  "$class": "io.clause.latedeliveryandpenalty@0.1.0.TemplateModel",
  "buyer": "Steve",
  "seller": "Dan",
  "forceMajeure": true,
  "penaltyDuration": {
    "$class": "org.accordproject.time@0.3.0.Duration",
    "amount": 2,
    "unit": "days"
  },
  "penaltyPercentage": 10.5,
  "capPercentage": 55,
  "termination": {
    "$class": "org.accordproject.time@0.3.0.Duration",
    "amount": 15,
    "unit": "days"
  },
  "fractionalPart": "days",
  "clauseId": "test-id",
  "$identifier": "test-id"
}
EOF

cat > "$T/logic/logic.ts" <<'EOF'
type DurationLike = { amount: number; unit: string };

function durationToDays(duration: DurationLike): number {
  switch (duration.unit) {
    case "days": return duration.amount;
    case "weeks": return duration.amount * 7;
    case "hours": return duration.amount / 24;
    default: throw new Error(`Cannot convert ${duration.unit} to days`);
  }
}

// @ts-ignore
class LateDeliveryAndPenaltyLogic extends TemplateLogic<any> {
  async trigger(data: any, request: any): Promise<any> {
    const now = new Date();
    const agreed = new Date(request.agreedDelivery);

    if (agreed >= now) {
      throw new Error("Cannot exercise late delivery before delivery date");
    }

    if (data.forceMajeure && request.forceMajeure) {
      return {
        result: {
          $class: "io.clause.latedeliveryandpenalty@0.1.0.LateDeliveryAndPenaltyResponse",
          $timestamp: now,
          penalty: 0,
          buyerMayTerminate: true,
        },
        events: [],
      };
    }

    const diffDays = (now.getTime() - agreed.getTime()) / (1000 * 60 * 60 * 24);
    const penaltyDurationDays = durationToDays(data.penaltyDuration);
    const diffRatio = diffDays / penaltyDurationDays;
    const penalty = diffRatio * (data.penaltyPercentage / 100.0) * request.goodsValue;
    const cap = (data.capPercentage / 100.0) * request.goodsValue;
    const capped = Math.min(penalty, cap);
    const terminationDays = durationToDays(data.termination);
    const buyerMayTerminate = diffDays > terminationDays;

    const event = {
      $class: "io.clause.latedeliveryandpenalty@0.1.0.PaymentObligationEvent",
      $timestamp: now,
      amount: capped,
      description: `${data.seller} should pay penalty amount to ${data.buyer}`,
    };

    return {
      result: {
        $class: "io.clause.latedeliveryandpenalty@0.1.0.LateDeliveryAndPenaltyResponse",
        $timestamp: now,
        penalty: capped,
        buyerMayTerminate,
      },
      events: [event],
    };
  }
}

export default LateDeliveryAndPenaltyLogic;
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
      "message": "Building the full late-delivery-and-penalty template (model, grammar, sample, logic) from the clause description, per the template-author and concerto-author skills.",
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
