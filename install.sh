#!/usr/bin/env bash
set -euo pipefail

AGY_DIR="${HOME}/.gemini/antigravity-cli"
TARGET_SCRIPT="${AGY_DIR}/statusline.py"
SETTINGS_FILE="${AGY_DIR}/settings.json"
RAW_URL="https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/statusline.py"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required. Please install Python 3 and try again." >&2
  exit 1
fi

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

# Only copy locally when executed directly as a file (never when piped via curl | bash)
SCRIPT_SOURCE="${BASH_SOURCE[0]:-}"
if [[ -n "${SCRIPT_SOURCE}" && -f "${SCRIPT_SOURCE}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${SCRIPT_SOURCE}")" && pwd)"
  if [[ -f "${SCRIPT_DIR}/statusline.py" ]]; then
    cp "${SCRIPT_DIR}/statusline.py" "${TARGET_SCRIPT}"
  else
    curl -fsSL "${RAW_URL}" -o "${TARGET_SCRIPT}"
  fi
else
  curl -fsSL "${RAW_URL}" -o "${TARGET_SCRIPT}"
fi

chmod +x "${TARGET_SCRIPT}"

python3 - "${SETTINGS_FILE}" <<'PY'
import json, os, shutil, sys

path = sys.argv[1]
data = {}
if os.path.exists(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if content:
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            backup = f"{path}.bak"
            shutil.copy2(path, backup)
            print(f"Warning: existing settings.json was invalid JSON; backed up to {backup}")
            data = {}

data["statusLine"] = {
    "type": "command",
    "command": "~/.gemini/antigravity-cli/statusline.py",
}

with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")
os.chmod(path, 0o600)
PY

echo ""
echo "Installed agy-statusline -> ${TARGET_SCRIPT}"
echo ""
printf '%s' '{"model":{"display_name":"Gemini 4 Neon (Medium)"},"agent_state":"idle","cycle_mode":"auto","context_window":{"context_window_size":1048576,"used_percentage":8.8},"quota":{"gemini-5h":{"remaining_fraction":0.77,"reset_in_seconds":16140},"gemini-weekly":{"remaining_fraction":0.71,"reset_in_seconds":565200}},"terminal_width":100}' | "${TARGET_SCRIPT}"
echo ""
echo "Next: run '/statusline enable' in agy or open a new agy session."
