# Frontend image: build the Vite bundle, serve it with nginx.
# Build from the repository root:  docker build -f deploy/frontend.Dockerfile -t ppdk-web .
FROM node:22-alpine AS build
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
