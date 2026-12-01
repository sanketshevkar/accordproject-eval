FROM node:20-bookworm-slim

WORKDIR /app

COPY model/ /app/model/
COPY text/ /app/text/
COPY skills/ /skills/

RUN npm install @accordproject/concerto-core@5.2.1
