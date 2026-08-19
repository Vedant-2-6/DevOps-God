FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev 2>/dev/null || true

FROM node:20-alpine
WORKDIR /app
RUN addgroup -g 10001 -S appgroup && adduser -u 10001 -S appuser -G appgroup
COPY --from=builder /app/node_modules ./node_modules
COPY server.js .

USER 10001
EXPOSE 3000
CMD ["node", "server.js"]
