The Accord Project template at `/app/latedeliveryandpenalty` fails to draft. Running:

```js
const { TemplateArchiveProcessor } = require("@accordproject/template-engine");
const { Template } = require("@accordproject/cicero-core");
const template = await Template.fromDirectory("/app/latedeliveryandpenalty");
const processor = new TemplateArchiveProcessor(template);
const data = JSON.parse(require("fs").readFileSync("/app/latedeliveryandpenalty/sample.json"));
await processor.draft(data, "markdown", {});
```

throws an error. Diagnose it and fix `/app/latedeliveryandpenalty/text/grammar.tem.md` so drafting succeeds. Do not change the model or any data files.
