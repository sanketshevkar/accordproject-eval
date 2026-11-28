You are given two Concerto models and a JSON instance:

- `/app/common.cto` defines `Money` in namespace `org.example.common@1.0.0`.
- `/app/order.cto` defines `Order` in namespace `org.example.order@1.0.0`.
- `/app/data.json` is an instance of `Order`.

Validating `/app/data.json` against the models currently fails. Diagnose the error and fix `/app/data.json` so that validation succeeds. Do not modify `/app/common.cto` or `/app/order.cto`.
