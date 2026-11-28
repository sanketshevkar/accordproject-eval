You are given the model (`/app/model/clause.cto`) and grammar (`/app/text/grammar.tem.md`) of the real `latedeliveryandpenalty` Accord Project template.

Add a new **optional** `Double` property named `expeditedShippingDiscountPercentage` to the `TemplateModel` asset in `/app/model/clause.cto`.

Then add a sentence to `/app/text/grammar.tem.md`, guarded by `{{#if expeditedShippingDiscountPercentage}} ... {{/if}}` (matching the existing `{{#if forceMajeure}}` style already in the file), stating that the penalty is reduced by `{{expeditedShippingDiscountPercentage}}%` if expedited shipping was used.

Do not change any other property, and do not modify `logic.ts`.
