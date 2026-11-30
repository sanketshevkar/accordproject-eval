You are drafting a smart legal clause from the following contract language:

> "In case of delayed delivery (except for Force Majeure cases), the Seller shall pay to the Buyer, for every [PENALTY DURATION] of delay, a penalty amounting to [PENALTY PERCENTAGE]% of the total value of the Equipment whose delivery has been delayed. Any fractional part of a [FRACTIONAL UNIT] is considered a full [FRACTIONAL UNIT]. The total amount of penalty shall not exceed [CAP PERCENTAGE]% of the total value of the Equipment involved in late delivery. If the delay is more than [TERMINATION DURATION], the Buyer is entitled to terminate this Contract."

Build a complete Accord Project single-clause template at `/app/template/` implementing this clause, using exactly this schema:

1. `package.json` — `accordproject.template: "clause"`, `accordproject.runtime: "typescript"`, `accordproject.cicero: "^2.0.0"`.
2. `model/model.cto` — namespace `io.clause.latedeliveryandpenalty@0.1.0`:
   - Import `Clause` from `org.accordproject.contract@0.2.0`, `Request`/`Response` from `org.accordproject.runtime@0.2.0`, `Duration`/`TemporalUnit` from `org.accordproject.time@0.3.0` (all `from https://models.accordproject.org/...`, matching the versions used elsewhere).
   - `transaction LateDeliveryAndPenaltyRequest extends Request { o Boolean forceMajeure; o DateTime agreedDelivery; o Double goodsValue }`
   - `transaction LateDeliveryAndPenaltyResponse extends Response { o Double penalty; o Boolean buyerMayTerminate }`
   - `event PaymentObligationEvent { o Double amount; o String description }`
   - `@template asset TemplateModel extends Clause { o String buyer; o String seller; o Boolean forceMajeure; o Duration penaltyDuration; o Double penaltyPercentage; o Double capPercentage; o Duration termination; o TemporalUnit fractionalPart }`
3. `text/grammar.tem.md` — grammar text implementing the clause language above, referencing the `TemplateModel` variables.
4. `text/sample.json` — a sample `TemplateModel` instance (include `clauseId` and `$identifier`) with concrete values for every field.
5. `logic/logic.ts` — a class extending the runtime-injected `TemplateLogic<any>` (suppress with `// @ts-ignore`), default-exported, implementing `trigger(data, request)`:
   - If `agreedDelivery` is not in the past, throw an error.
   - If both `data.forceMajeure` and `request.forceMajeure` are true, return `penalty: 0, buyerMayTerminate: true`, no events.
   - Otherwise compute the prorated penalty (ratio of days-late to `penaltyDuration`, times `penaltyPercentage`, times `goodsValue`), capped at `capPercentage` of `goodsValue`, emit one `PaymentObligationEvent`, and set `buyerMayTerminate` to whether days-late exceeds `termination`.

Use the available skills for guidance.
