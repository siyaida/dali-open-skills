# frontend/Dockerfile for a liberated Emergent React app (CRA + craco). Build context: ./frontend
# Stage 1 builds static files; stage 2 serves them with nginx. For a Next.js export, use a Node
# runtime image instead and proxy to it from Caddy.
FROM node:24-alpine AS build
WORKDIR /src

COPY package.json yarn.lock* package-lock.json* pnpm-lock.yaml* ./
RUN if [ -f yarn.lock ]; then \
      (command -v yarn >/dev/null || npm install -g yarn@1) && yarn install --frozen-lockfile; \
    elif [ -f pnpm-lock.yaml ]; then \
      npm install -g pnpm && pnpm install --frozen-lockfile; \
    else \
      npm ci --no-audit --no-fund; \
    fi

# Empty means same origin: the code appends /api itself (gotcha E12).
# This is a BUILD argument; changing it later needs a rebuild.
ARG REACT_APP_BACKEND_URL=""
ENV REACT_APP_BACKEND_URL=${REACT_APP_BACKEND_URL} GENERATE_SOURCEMAP=false

COPY . .
RUN if [ -f yarn.lock ]; then yarn build; elif [ -f pnpm-lock.yaml ]; then pnpm build; else npm run build; fi

FROM nginx:1.30-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/build /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q --spider http://localhost/healthz || exit 1
