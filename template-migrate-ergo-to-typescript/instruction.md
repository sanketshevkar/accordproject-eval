The template at `/app/latedeliveryandpenalty` is a Cicero 0.22 template with Ergo logic (`logic/logic.ergo`). Migrate it to Cicero 0.25's TypeScript runtime, following the Category A (has logic, stateless) migration steps:

1. **`package.json`**: set `accordproject.runtime` to `"typescript"`, `accordproject.cicero` to `"^0.25.0"`, remove the `devDependencies`/`scripts.test` cucumber entries.
2. **`model/clause.cto`**:
   - Version the namespace: `io.clause.latedeliveryandpenalty@0.1.0`.
   - Update imports to the versioned, selective form (see the migration guide for the exact mappings) — only import what's used.
   - Remove `org.accordproject.party.*` and `org.accordproject.money.*` imports: replace the `--> Party buyer`/`--> Party seller` relationships with plain `String` fields, and replace any `MonetaryAmount` fields with plain `Double` fields.
   - Rename the main asset to `TemplateModel`, decorate it `@template`, and change its supertype from `Contract` to `Clause`.
   - Add an `event PaymentObligationEvent { o Double amount; o String description; }` declaration (replacing the Ergo `emit PaymentObligation{...}`).
3. **`logic/logic.ts`**: port `logic/logic.ergo`'s formula to a TypeScript class extending the runtime-injected `TemplateLogic<ITemplateModel>` (suppress with `// @ts-ignore`, do not import or define `TemplateLogic` yourself), default-exported, implementing `async trigger(data, request)` with the same behavior as the original Ergo logic (force majeure short-circuit, pro-rata penalty capped at `capPercentage`, termination threshold, one `PaymentObligationEvent` emitted on the non-force-majeure path).
4. **`request.json`**: update its `$class` to the new versioned namespace.
5. **Delete** `logic/logic.ergo`, `test/*.feature`, and `.cucumber.js`.

Use the template-migrate skill for the exact translation rules.

Behavioral fidelity: Ergo's `diffDurationAs(now, agreed, days)` and `durationAs` use whole-number arithmetic, so the lateness is truncated to whole days before it is compared against the termination threshold or divided by `penaltyDuration`. Durations may use any `TemporalUnit` (`seconds`, `minutes`, `hours`, `days`, `weeks`).
