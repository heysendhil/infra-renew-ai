# Phase 24, Task 24.1 — frontend Dockerfile.
#
# 3-stage build using Next.js's `output: "standalone"` (next.config.ts,
# added this phase, verified locally with a real `npm run build`
# before this file was written - see docs/phases/phase-24-docker/test.md):
# only the traced-as-used node_modules subset reaches the final image,
# not the full dev dependency tree.

FROM node:20-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:20-slim AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# BACKEND_URL is a build-time-irrelevant, runtime-only value (Server
# Actions read it from process.env at request time - lib/api.ts) - no
# credential/secret is ever needed to build this image.
RUN npm run build

FROM node:20-slim AS runner
WORKDIR /app
ENV NODE_ENV=production

# The standalone server only needs these 3 things - never the full
# source tree or the dev-time node_modules.
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

EXPOSE 3000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD node -e "fetch('http://localhost:3000/').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["node", "server.js"]
