#!/usr/bin/env bash
# Mutation testing with cosmic-ray.
#
# cosmic-ray edits source files in place, so each target runs on a throwaway
# copy of the repo (your working tree, minus git-ignored files). Your
# checkout is never modified. Reports land in mutation/reports/.
#
#   mutation/run.sh                    # all targets: rabbit_service, main, rabbit
#   mutation/run.sh rabbit_service     # one target
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ -d "$ROOT/.venv/bin" ] && export PATH="$ROOT/.venv/bin:$PATH"
REPORTS="$ROOT/mutation/reports"
mkdir -p "$REPORTS"

[ $# -eq 0 ] && set -- rabbit_service main rabbit

for target in "$@"; do
  config="$ROOT/mutation/$target.toml"
  [ -f "$config" ] || { echo "No config: $config" >&2; exit 1; }

  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  (cd "$ROOT" && git ls-files --cached --others --exclude-standard) | rsync -a --files-from=- "$ROOT/" "$work/"
  cp "$config" "$work/cosmic-ray.toml"

  echo "== $target: $(cd "$work" && cosmic-ray init cosmic-ray.toml session.sqlite && cosmic-ray dump session.sqlite | wc -l | tr -d ' ') mutants"
  (
    cd "$work"
    cosmic-ray baseline cosmic-ray.toml
    cosmic-ray exec cosmic-ray.toml session.sqlite
    cr-report session.sqlite --show-pending > "$REPORTS/$target.txt"
    cr-html session.sqlite > "$REPORTS/$target.html"
  )
  tail -4 "$REPORTS/$target.txt"
  rm -rf "$work"
  trap - EXIT
done
