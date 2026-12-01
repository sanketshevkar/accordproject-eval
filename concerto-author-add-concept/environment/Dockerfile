FROM node:20-bookworm-slim

WORKDIR /app

COPY model.cto /app/model.cto
COPY skills/ /skills/

RUN npm install @accordproject/concerto-core@5.2.1
