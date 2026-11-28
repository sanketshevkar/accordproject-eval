FROM node:20-bookworm-slim

WORKDIR /app

COPY model/ /app/model/
COPY text/ /app/text/
COPY skills/ /skills/

RUN npm install -D tsx@4 typescript@5
