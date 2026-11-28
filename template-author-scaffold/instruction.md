Scaffold a new Accord Project single-clause template in `/app/template/`, containing:

1. `model/model.cto` — namespace `org.example.flatfee@1.0.0`, with:
   - a concept `TemplateModel` holding a required `Double` property `flatFee` (the clause parameter).
   - a transaction `FlatFeeRequest` with a required `Boolean` property `isLate`.
   - a transaction `FlatFeeResponse` with a required `Double` property `feeDue`.
2. `text/grammar.tem.md` — grammar text that references `{{flatFee}}` as a template variable.
3. `text/sample.json` — a sample instance of `TemplateModel` with a concrete `flatFee` value, that validates against the model.
4. `package.json` — with an `accordproject` field: `template: "clause"`, `runtime: "typescript"`, `cicero: "^2.0.0"`.

Use whatever skill(s) are available to you for authoring Concerto models and Accord Project templates.
