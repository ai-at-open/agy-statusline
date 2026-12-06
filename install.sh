#!/usr/bin/env bash
set -euo pipefail

AGY_DIR="${HOME}/.gemini/antigravity-cli"
TARGET_SCRIPT="${AGY_DIR}/statusline.py"
SETTINGS_FILE="${AGY_DIR}/settings.json"
RAW_URL="https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/statusline.py"

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "${TARGET_SCRIPT}"
  if [[ -f "${SETTINGS_FILE}" ]]; then
    python3 - "${SETTINGS_FILE}" <<'PY'
import json, os, sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)

if "statusLine" in data:
    del data["statusLine"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.chmod(path, 0o600)
    print(f"Removed statusLine from {path}")
else:
    print("No statusLine entry found in settings.json")
PY
  fi
  echo "Uninstalled agy-statusline."
  exit 0
fi

mkdir -p "${AGY_DIR}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [[ -n "${SCRIPT_DIR}" && -f "${SCRIPT_DIR}/statusline.py" ]]; then
  cp "${SCRIPT_DIR}/statusline.py" "${TARGET_SCRIPT}"
else
  curl -fsSL "${RAW_URL}" -o "${TARGET_SCRIPT}"
fi

chmod +x "${TARGET_SCRIPT}"

python3 - "${SETTINGS_FILE}" <<'PY'
import json, os, sys

path = sys.argv[1]
data = {}
if os.path.exists(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
        if content:
            data = json.loads(content)

data["statusLine"] = {
    "type": "command",
    "command": "~/.gemini/antigravity-cli/statusline.py",
}

with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")
os.chmod(path, 0o600)
PY

echo "Installed agy-statusline to ${TARGET_SCRIPT}"
echo "Run '/statusline enable' in agy or start a new agy session to see it."
