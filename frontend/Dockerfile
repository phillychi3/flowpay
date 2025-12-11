FROM node:20-alpine AS builder

WORKDIR /app


COPY package*.json ./
COPY pnpm-lock.yaml* ./


RUN npm install -g pnpm && pnpm install --frozen-lockfile


COPY . .


RUN pnpm run build


FROM node:20-alpine

WORKDIR /app


COPY package*.json ./
COPY pnpm-lock.yaml* ./


RUN npm install -g pnpm && pnpm install --prod --frozen-lockfile


COPY --from=builder /app/build ./build


EXPOSE 3000


ENV NODE_ENV=production

# 啟動命令
CMD ["node", "build"]
