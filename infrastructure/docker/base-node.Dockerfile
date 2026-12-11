FROM node:22-alpine

WORKDIR /app
RUN apk upgrade --no-cache && \
    chown -R node:node /app

USER node
EXPOSE 3000
