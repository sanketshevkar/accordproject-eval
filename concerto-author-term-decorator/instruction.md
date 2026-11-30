You are given a Concerto model at `/app/model.cto` defining a `RentalAgreement` concept.

Edit `/app/model.cto` to apply the `@Term` decorator to two properties:

- `monthlyRent` → `@Term("Monthly Rent")`
- `securityDeposit` → `@Term("Security Deposit")`

Leave `tenantName` undecorated, and do not change any property's type or name.
