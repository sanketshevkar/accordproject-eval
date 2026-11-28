The template at `/app/latedeliveryandpenalty` fails to load:

```js
const { Template } = require("@accordproject/cicero-core");
await Template.fromDirectory("/app/latedeliveryandpenalty");
```

throws an error. Diagnose and fix `/app/latedeliveryandpenalty/model/clause.cto` so the template loads successfully. Change only what's necessary to fix this specific error.
