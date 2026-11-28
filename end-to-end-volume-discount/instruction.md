You are drafting a smart legal clause from the following contract language:

> "The Buyer shall receive a volume discount based on order quantity: [TIER 1 DISCOUNT]% for orders of [TIER 1 THRESHOLD] units or more, [TIER 2 DISCOUNT]% for orders of [TIER 2 THRESHOLD] units or more, and [TIER 3 DISCOUNT]% for orders of [TIER 3 THRESHOLD] units or more. Thresholds and discounts are not cumulative — only the highest qualifying tier applies."

Build a complete Accord Project single-clause template at `/app/template/` implementing this clause, using exactly this schema:

1. `package.json` — `accordproject.template: "clause"`, `accordproject.runtime: "typescript"`, `accordproject.cicero: "^2.0.0"`.
2. `model/model.cto` — namespace `org.example.volumediscount@1.0.0`:
   - Import `Clause` from `org.accordproject.contract@0.2.0` and `Request`/`Response` from `org.accordproject.runtime@0.2.0` (both `from https://models.accordproject.org/...`, matching the versions used elsewhere).
   - `transaction VolumeDiscountRequest extends Request { o Integer orderVolume; o Double unitPrice }`
   - `transaction VolumeDiscountResponse extends Response { o Double discountedPrice; o Double discountPercentage }`
   - `@template asset TemplateModel extends Clause { o Integer tier1Threshold; o Double tier1DiscountPercentage; o Integer tier2Threshold; o Double tier2DiscountPercentage; o Integer tier3Threshold; o Double tier3DiscountPercentage }`
3. `text/grammar.tem.md` — grammar text implementing the clause language above, referencing the `TemplateModel` variables.
4. `text/sample.json` — a sample `TemplateModel` instance (include `clauseId` and `$identifier`) with concrete values for every field, where `tier1Threshold < tier2Threshold < tier3Threshold` and `tier1DiscountPercentage < tier2DiscountPercentage < tier3DiscountPercentage`.
5. `logic/logic.ts` — a class extending the runtime-injected `TemplateLogic<any>` (suppress with `// @ts-ignore`), default-exported, implementing `trigger(data, request)`:
   - Determine the applicable `discountPercentage` by checking the **highest** threshold the `orderVolume` meets or exceeds (tier 3 first, then tier 2, then tier 1); `0` if none are met.
   - `discountedPrice = unitPrice * orderVolume * (1 - discountPercentage / 100)`.

Use the available skills for guidance.
