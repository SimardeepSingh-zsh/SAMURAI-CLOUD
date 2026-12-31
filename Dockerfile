# syntax=docker/dockerfile:1

# Stage 1 builds the static site from the repository's files.
# Stage 2 serves it with nginx as a non-root user on port 8080.
FROM python:3.15-alpine AS build
WORKDIR /src
COPY tools/ tools/
COPY site/ site/
COPY profiles/ profiles/
COPY scripts/ scripts/
COPY cloud/ cloud/
COPY CONTRIBUTING.md ./
ARG SITE_COMMIT=local
ARG SITE_REPO_URL=https://github.com/SimardeepSingh-zsh/SAMURAI-CLOUD
RUN SITE_COMMIT="${SITE_COMMIT}" SITE_REPO_URL="${SITE_REPO_URL}" \
    python3 tools/build_site.py --out /dist

# The slim variant leaves out nginx modules this site doesn't use (njs, xslt,
# geoip, image filter), which keeps the attack surface small.
FROM nginx/nginx-unprivileged:1.30-alpine-slim
LABEL org.opencontainers.image.title="Samurai Cloud" \
      org.opencontainers.image.description="Community site for SAMURAI-CLOUD contributors, built from the repository's files" \
      org.opencontainers.image.source="https://github.com/SimardeepSingh-zsh/SAMURAI-CLOUD" \
      org.opencontainers.image.licenses="GPL-3.0-only"
ENV NGINX_ENTRYPOINT_QUIET_LOGS=1
# Apply Alpine security fixes released since the base image was built.
USER root
RUN apk upgrade --no-cache
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /dist /usr/share/nginx/html
USER 101
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
