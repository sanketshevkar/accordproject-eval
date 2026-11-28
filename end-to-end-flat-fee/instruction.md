You are drafting a smart legal clause from the following contract language:

> "If delivery is late, the Contractor shall pay the Client a flat fee of [FLAT FEE] USD."

Build a complete Accord Project single-clause template at `/app/template/` that implements this clause:

1. `package.json` — `accordproject.template: "clause"`, `accordproject.runtime: "typescript"`, `accordproject.cicero: "^2.0.0"`.
2. `model/model.cto` — namespace `org.example.flatlatefee@1.0.0`:
   - Import `Clause` from `org.accordproject.contract@0.2.0` (`from https://models.accordproject.org/accordproject/contract@0.2.0.cto`) and `Request`/`Response` from `org.accordproject.runtime@0.2.0` (`from https://models.accordproject.org/accordproject/runtime@0.2.0.cto`).
   - `transaction FlatLateFeeRequest extends Request { o Boolean isLate }`
   - `transaction FlatLateFeeResponse extends Response { o Double feeDue }`
   - `@template asset TemplateModel extends Clause { o Double flatFee }`
3. `text/grammar.tem.md` — grammar text referencing `{{flatFee}}`.
4. `text/sample.json` — a sample `TemplateModel` instance (include `clauseId` and `$identifier`) with a concrete `flatFee` value.
5. `logic/logic.ts` — a class extending the runtime-injected `TemplateLogic<any>` (suppress with `// @ts-ignore`, do not import/define `TemplateLogic`), default-exported, implementing `trigger(data, request)`: `feeDue = request.isLate ? data.flatFee : 0`.

Use the available skills for guidance.
