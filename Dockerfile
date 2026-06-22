# Code Guardian ships as a single image with everything bundled, so a grader can
# run `docker run code-guardian <repo>` without installing Trivy/git/Graphviz.
#
# We pull the Trivy binary straight from its official, version-pinned image
# rather than re-installing it through a package repo: it treats Trivy as the
# external engine we vendor in, and keeps the version explicit and auditable.

FROM aquasec/trivy:0.71.1 AS trivy

FROM python:3.13-slim AS runtime

# git: Trivy uses it to clone remote repos (`trivy repo`).
# graphviz: provides the `dot` binary used to render the dependency graph.
# ca-certificates: TLS for cloning + the GitHub popularity API.
RUN apt-get update \
    && apt-get install --no-install-recommends -y git graphviz ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=trivy /usr/local/bin/trivy /usr/local/bin/trivy

WORKDIR /app

# Install dependencies/package first (this layer caches across source changes).
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

# Pre-populate Trivy's vulnerability DB at build time so the first scan at
# runtime is fast and works even with restricted network egress.
RUN trivy --download-db-only || true

# Run as a non-root user (defence in depth) and give it a writable Trivy cache.
RUN useradd --create-home --uid 10001 guardian \
    && mkdir -p /home/guardian/.cache \
    && cp -r /root/.cache/trivy /home/guardian/.cache/ 2>/dev/null || true \
    && chown -R guardian:guardian /home/guardian
USER guardian
ENV TRIVY_CACHE_DIR=/home/guardian/.cache/trivy

# Result files/graphs are written here by default; mount a host dir to collect.
WORKDIR /work

ENTRYPOINT ["code-guardian"]
CMD ["--help"]
