# syntax=docker/dockerfile:1
# Build from the repository root: the client types are generated from /contracts.
#   docker build -f frontend/apps/web/Dockerfile .

FROM node:22-alpine AS build
ENV PNPM_HOME=/pnpm
ENV PATH=$PNPM_HOME:$PATH
RUN corepack enable && corepack prepare pnpm@10.13.1 --activate
WORKDIR /app/frontend
COPY frontend/ ./
COPY contracts/ /app/contracts/
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
    pnpm config set store-dir /pnpm/store && \
    pnpm install --frozen-lockfile --filter "@yaviene/web..."
RUN pnpm generate && pnpm build

FROM caddy:2-alpine
COPY frontend/apps/web/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/frontend/apps/web/dist /srv
EXPOSE 80
