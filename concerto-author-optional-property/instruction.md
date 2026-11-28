You are given a Concerto model at `/app/model.cto` defining a `Customer` concept. Its `middleName` field is required but uses `default=""` as a workaround to tolerate missing values.

Edit `/app/model.cto` to make `middleName` a proper optional property (remove the `default=""` workaround, mark it `optional`) instead of a required field with a default. Do not change `name`, `email`, or any other part of the model.
