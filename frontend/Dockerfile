# Etapas: «dependencias» (npm ci con package-lock.json), «desarrollo» (Vite), «compilacion» y «produccion» (nginx).
FROM node:22-alpine AS dependencias
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM dependencias AS desarrollo
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev"]

FROM dependencias AS compilacion
COPY . .
RUN npm run build

FROM nginx:1.30.8-alpine@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 AS produccion
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=compilacion /app/dist /usr/share/nginx/html
EXPOSE 80
