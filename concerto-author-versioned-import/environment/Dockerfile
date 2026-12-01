FROM node:20-bookworm-slim

WORKDIR /app

COPY common.cto /app/common.cto
COPY order.cto /app/order.cto
COPY skills/ /skills/

RUN npm install @accordproject/concerto-core@5.2.1
