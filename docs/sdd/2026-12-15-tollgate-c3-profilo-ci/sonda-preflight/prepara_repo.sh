#!/usr/bin/env bash
# Rende repo una copia `git archive` sotto /tmp/tollgate-scan-… (git init più un commit), come
# vuole tests/test_b1_scripts.py (usa `git ls-files`). Uso: prepara_repo.sh <copia>
set -euo pipefail
case "$1" in /tmp/tollgate-scan-*) ;; *) echo "solo sotto /tmp/tollgate-scan-" >&2; exit 2;; esac
cd "$1"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
git init -q -b main .
git add -A
git -c user.name=sonda -c user.email=sonda@example.invalid commit -q -m "copia della sonda pre-flight"
git status --short | wc -l
git ls-files | wc -l
