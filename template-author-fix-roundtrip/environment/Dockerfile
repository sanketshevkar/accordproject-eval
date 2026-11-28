FROM node:20-bookworm-slim

WORKDIR /app

COPY latedeliveryandpenalty/ /app/latedeliveryandpenalty/
COPY skills/ /skills/

RUN npm install @accordproject/cicero-core@3 @accordproject/template-engine@5
