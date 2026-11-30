You are given two Concerto models:

- `/app/common.cto` defines a `Money` concept in namespace `org.example.common@1.0.0`.
- `/app/order.cto` defines an `Order` concept in namespace `org.example.order@1.0.0`.

Edit `/app/order.cto` to:

1. Import `Money` from `org.example.common@1.0.0`.
2. Add a required property `totalPrice` of type `Money` to `Order`.

Do not modify `/app/common.cto`, and do not change `Order`'s existing properties.
