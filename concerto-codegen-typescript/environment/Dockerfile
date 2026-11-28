FROM node:20-bookworm-slim

WORKDIR /app

COPY model.cto /app/model.cto
COPY package.json /app/package.json
COPY skills/ /skills/

RUN npm install -g typescript@5
