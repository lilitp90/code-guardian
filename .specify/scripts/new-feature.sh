#!/usr/bin/env bash
# Scaffold a new spec-driven feature folder from the templates.
#
# Zero dependencies: pure bash + coreutils. No installs, no network.
#
# Usage:
#   .specify/scripts/new-feature.sh "warn on unpinned manifests"
#
# Creates specs/NNN-warn-on-unpinned-manifests/{spec,plan,tasks}.md with the
# next sequential number, pre-filled from .specify/templates/.

set -euo pipefail

# Resolve repo root from this script's location (works from any cwd).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
TEMPLATES="${ROOT}/.specify/templates"
SPECS="${ROOT}/specs"

if [[ $# -lt 1 ]]; then
  echo "usage: $(basename "$0") \"<feature description>\"" >&2
  exit 2
fi

description="$*"

# Slugify: lowercase, spaces/underscores -> dashes, strip non [a-z0-9-], squeeze.
slug="$(printf '%s' "$description" \
  | tr '[:upper:]' '[:lower:]' \
  | tr ' _' '--' \
  | tr -cd 'a-z0-9-' \
  | sed -E 's/-+/-/g; s/^-//; s/-$//')"
slug="${slug:-feature}"

# Next number: highest existing NNN in specs/ + 1, zero-padded to 3.
mkdir -p "${SPECS}"
last=0
for d in "${SPECS}"/*/; do
  name="$(basename "$d")"
  num="${name%%-*}"
  if [[ "$num" =~ ^[0-9]+$ ]]; then
    n=$((10#$num))
    (( n > last )) && last=$n
  fi
done
next="$(printf '%03d' $((last + 1)))"

dir="${SPECS}/${next}-${slug}"
if [[ -d "$dir" ]]; then
  echo "error: ${dir} already exists" >&2
  exit 1
fi
mkdir -p "$dir"

cp "${TEMPLATES}/spec-template.md"  "${dir}/spec.md"
cp "${TEMPLATES}/plan-template.md"  "${dir}/plan.md"
cp "${TEMPLATES}/tasks-template.md" "${dir}/tasks.md"

# Best-effort: stamp the ID, name, and date into the new files.
today="$(date +%Y-%m-%d)"
for f in spec plan tasks; do
  file="${dir}/${f}.md"
  # macOS/BSD and GNU sed differ on -i; write via temp file for portability.
  tmp="$(mktemp)"
  sed -e "s/<FEATURE NAME>/${description}/g" \
      -e "s/<NNN-short-slug>/${next}-${slug}/g" \
      -e "s/<YYYY-MM-DD>/${today}/g" \
      "$file" > "$tmp" && mv "$tmp" "$file"
done

echo "Created ${dir#"${ROOT}/"}/"
echo "  spec.md   <- describe the what/why, resolve [NEEDS CLARIFICATION]"
echo "  plan.md   <- the how + Constitution check (after the spec is clarified)"
echo "  tasks.md  <- ordered, testable units (after the plan is approved)"
