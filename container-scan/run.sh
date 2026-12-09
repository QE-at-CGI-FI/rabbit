#!/usr/bin/env bash
# Check how well and how securely the two images are built.
#   hadolint     lints the Dockerfiles (best practices)
#   trivy config checks the Dockerfiles for security misconfigurations
#   trivy image  scans the built images for known vulnerabilities and secrets
# Reports go to container-scan/reports/. Needs docker, hadolint and trivy
# (brew install hadolint trivy).
set -uo pipefail

cd "$(dirname "$0")/.."
out=container-scan/reports
mkdir -p "$out"

echo "== hadolint"
hadolint --no-color Dockerfile Dockerfile.rabbit | tee "$out/hadolint.txt"

echo "== trivy config"
trivy config --quiet --format table . | tee "$out/trivy-config.txt"

for target in api:Dockerfile rabbit:Dockerfile.rabbit; do
  name=${target%%:*}
  dockerfile=${target#*:}
  echo "== trivy image ($name)"
  docker build --pull -q -t "rabbit-$name:scan" -f "$dockerfile" . >/dev/null || exit 1
  trivy image --quiet --scanners vuln,secret --format table \
    "rabbit-$name:scan" > "$out/trivy-image-$name.txt"
  echo "fixable only:"
  trivy image --quiet --scanners vuln --ignore-unfixed --severity HIGH,CRITICAL \
    --format table "rabbit-$name:scan" | tee "$out/trivy-image-$name-fixable.txt" | tail -25
done

echo "== user the containers run as"
for name in api rabbit; do
  printf '%s: ' "$name"; docker run --rm "rabbit-$name:scan" id
done | tee "$out/user.txt"
