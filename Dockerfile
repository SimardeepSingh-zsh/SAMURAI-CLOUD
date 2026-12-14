# This repository is a static site (index.html, styles.css, profiles/), so
# serve it with nginx. The previous Python/gunicorn template referenced a
# requirements.txt and a "yourapp" module that do not exist, so it never built.
# nginx-unprivileged runs as a non-root user and listens on 8080.
FROM nginxinc/nginx-unprivileged:stable-alpine

COPY index.html styles.css /usr/share/nginx/html/
COPY profiles/ /usr/share/nginx/html/profiles/

EXPOSE 8080
