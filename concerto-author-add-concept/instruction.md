You are given a Concerto model at `/app/model.cto`, which currently defines a `PurchaseOrder` concept.

Edit `/app/model.cto` to:

1. Add a new `concept ShippingAddress` in the same namespace with:
   - required `String` properties: `street`, `city`, `postalCode`
   - an optional `String` property: `company`
2. Add a required property `shippingAddress` of type `ShippingAddress` to `PurchaseOrder`.

Do not change any of `PurchaseOrder`'s existing properties.
