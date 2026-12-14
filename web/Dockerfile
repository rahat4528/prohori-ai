FROM node:20.18-alpine3.20 AS builder

WORKDIR /app

ARG VITE_API_BASE=http://localhost:8000
ARG VITE_WS_URL=
ENV VITE_API_BASE=$VITE_API_BASE \
    VITE_WS_URL=$VITE_WS_URL

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:1.27.3-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

# Configure unprivileged nginx runtime cleanly without root privileges
RUN sed -i 's|/var/run/nginx.pid|/tmp/nginx.pid|g; s|^user  nginx;|# user nginx;|g' /etc/nginx/nginx.conf \
    && chown -R nginx:nginx /var/cache/nginx /var/log/nginx /etc/nginx/conf.d /tmp

USER nginx

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
