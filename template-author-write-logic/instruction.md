You are given the model (`/app/model/model.cto`) and grammar (`/app/text/grammar.tem.md`) for a daily-late-fee clause template.

Write `/app/logic/logic.ts` implementing the clause's trigger logic as a class extending the runtime-injected `TemplateLogic<ITemplateModel>` (do not import or define `TemplateLogic` yourself — it is injected by the runtime; suppress the missing-reference error with `// @ts-ignore` on the class line), default-exported.

The `trigger(data, request)` method must compute `feeDue`:
- `feeDue = min(daysLate * dailyLateFee, capAmount)` if `daysLate > 0`
- `feeDue = 0` if `daysLate <= 0`

Return `{ result: { $class: "org.example.dailylatefee@1.0.0.DailyLateFeeResponse", feeDue }, events: [] }`.
