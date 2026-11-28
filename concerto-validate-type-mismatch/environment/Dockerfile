FROM node:20-bookworm-slim

WORKDIR /app

COPY model.cto /app/model.cto
COPY data.json /app/data.json

# Best-effort: make the model read-only (the verifier's pristine copy is the real guard).
RUN chmod 444 /app/model.cto

COPY skills/ /skills/
