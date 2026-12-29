FROM node:22-slim AS build
WORKDIR /app
COPY shared shared
COPY frontend/admin-panel/package*.json frontend/admin-panel/
RUN cd frontend/admin-panel && npm ci
COPY frontend/admin-panel frontend/admin-panel
RUN cd frontend/admin-panel && VITE_API_URL=/api/v1 npm run build
COPY frontend/director-panel/package*.json frontend/director-panel/
RUN cd frontend/director-panel && npm ci
COPY frontend/director-panel frontend/director-panel
RUN cd frontend/director-panel && VITE_API_URL=/api/v1 npm run build

FROM caddy:2
COPY infrastructure/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/frontend/admin-panel/dist /srv/admin
COPY --from=build /app/frontend/director-panel/dist /srv/director
