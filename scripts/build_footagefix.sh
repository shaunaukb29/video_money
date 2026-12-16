#!/usr/bin/env bash
set -euo pipefail

PINNED_COMMIT="3cdb49db2a41fdab7c03daf86c941d242476c39f"
REPO_URL="https://github.com/lelanddutcher/video-file-repair.git"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENGINE_DIR="${ROOT_DIR}/engine/footagefix"
BIN_DIR="${ROOT_DIR}/bin"

if [[ ! -d "${ENGINE_DIR}/.git" ]]; then
  mkdir -p "${ROOT_DIR}/engine"
  git clone "${REPO_URL}" "${ENGINE_DIR}"
fi

git -C "${ENGINE_DIR}" fetch --tags --quiet || true
git -C "${ENGINE_DIR}" checkout "${PINNED_COMMIT}"

cargo build --release --manifest-path "${ENGINE_DIR}/Cargo.toml" -p footagefix

mkdir -p "${BIN_DIR}"
cp "${ENGINE_DIR}/target/release/footagefix" "${BIN_DIR}/footagefix"
chmod +x "${BIN_DIR}/footagefix"

echo "Built footagefix at ${BIN_DIR}/footagefix"
shasum -a 256 "${BIN_DIR}/footagefix" || sha256sum "${BIN_DIR}/footagefix"
"${BIN_DIR}/footagefix" --help >/dev/null
echo "CLI health check passed."
