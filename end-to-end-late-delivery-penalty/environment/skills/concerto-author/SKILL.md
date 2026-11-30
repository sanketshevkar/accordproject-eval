# concerto-author

Help users author and edit [Concerto](https://github.com/accordproject/concerto) model files (`.cto`).

## When to use

- A new `.cto` file is being created
- Adding `concept`, `enum`, `participant`, `asset`, `transaction`, or `event` declarations
- Adding properties, relationships, or imports across namespaces
- Applying decorators (`@Term`, `@DecoratorCommand`, custom decorators)
- Versioning a namespace (`namespace org.example@1.2.3`)

## Approach

1. **Read the existing model first.** Understand the namespace, version, imports, and existing types before adding anything.
2. **Choose the right declaration kind:**
   - `concept` — pure data structure, no identity
   - `asset` — uniquely identifiable thing (`identified by`)
   - `participant` — actor in the system
   - `transaction` — submittable action, time-stamped
   - `event` — emitted notification
   - `enum` — closed set of values
3. **Use scalars and `Optional` properties** rather than nullable workarounds. Properties default to required.
4. **Use versioned namespace imports** (`import org.example@1.2.3.{TypeA, TypeB}`) when the source namespace is versioned.
5. **Validate after edits** with the Concerto CLI. `parse` only checks syntax: it happily accepts a model with an undeclared type or a bad import. Use `compile` to resolve the whole model: `npx -y @accordproject/concerto-cli@4.2.0 compile --model <files> --target typescript --output /tmp/concerto-check`. To check data against the model, use `validate --model <files> --input <instance.json>` with a representative sample instance. The CLI exits 0 even on failure, so read the output for `error` lines (and `Input is valid` for `validate`).

## Reference

- [Concerto language docs](https://concerto.accordproject.org)
- [Concerto CLI](https://github.com/accordproject/concerto/tree/main/packages/concerto-cli)
- Tracking issue: [accordproject/concerto#1222](https://github.com/accordproject/concerto/issues/1222)

## Out of scope

- Generating code from a model → use `concerto-codegen`
- Validating JSON instances → run `npx -y @accordproject/concerto-cli@4.2.0 validate --model <model.cto> --input <data.json>` (the `concerto-validate` skill is not bundled in this task)
- Migrating across Concerto major versions → use `concerto-migrate`
