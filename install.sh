#!/usr/bin/env bash
set -euo pipefail

AGY_DIR="${HOME}/.gemini/antigravity-cli"
TARGET_SCRIPT="${AGY_DIR}/statusline.py"
SETTINGS_FILE="${AGY_DIR}/settings.json"
RELEASE_URL="https://github.com/ai-at-open/agy-statusline/releases/latest/download/statusline.py"
RAW_URL="https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/statusline.py"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required. Please install Python 3 and try again." >&2
  exit 1
fi

UNINSTALL=0
THEME=""
STYLE=""
SHOW=""
HIDE=""
WARN_TOKENS=""
PADDING=""
STACK=0
COMPACT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    --theme)
      THEME="${2:-}"
      shift 2
      ;;
    --theme=*)
      THEME="${1#--theme=}"
      shift
      ;;
    --style)
      STYLE="${2:-}"
      shift 2
      ;;
    --style=*)
      STYLE="${1#--style=}"
      shift
      ;;
    --show)
      SHOW="${2:-}"
      shift 2
      ;;
    --show=*)
      SHOW="${1#--show=}"
      shift
      ;;
    --hide)
      HIDE="${2:-}"
      shift 2
      ;;
    --hide=*)
      HIDE="${1#--hide=}"
      shift
      ;;
    --warn-tokens)
      WARN_TOKENS="${2:-}"
      shift 2
      ;;
    --warn-tokens=*)
      WARN_TOKENS="${1#--warn-tokens=}"
      shift
      ;;
    --padding)
      PADDING="${2:-}"
      shift 2
      ;;
    --padding=*)
      PADDING="${1#--padding=}"
      shift
      ;;
    --stack)
      STACK=1
      shift
      ;;
    --compact)
      COMPACT=1
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      echo "Usage: install.sh [--style <name>] [--theme <name>] [--show <list>] [--hide <list>] [--warn-tokens <size>] [--padding <n>] [--stack] [--compact] [--uninstall]" >&2
      exit 1
      ;;
  esac
done

if [[ "${UNINSTALL}" -eq 1 ]]; then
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
    curl -fsSL "${RELEASE_URL}" -o "${TARGET_SCRIPT}" || curl -fsSL "${RAW_URL}" -o "${TARGET_SCRIPT}"
  fi
else
  curl -fsSL "${RELEASE_URL}" -o "${TARGET_SCRIPT}" || curl -fsSL "${RAW_URL}" -o "${TARGET_SCRIPT}"
fi

chmod +x "${TARGET_SCRIPT}"

CMD="~/.gemini/antigravity-cli/statusline.py"
PREVIEW_ARGS=(--preview)
if [[ -n "${STYLE}" ]]; then
  CMD="${CMD} --style ${STYLE}"
  PREVIEW_ARGS+=(--style "${STYLE}")
fi
if [[ -n "${THEME}" ]]; then
  CMD="${CMD} --theme ${THEME}"
  PREVIEW_ARGS+=(--theme "${THEME}")
fi
if [[ -n "${SHOW}" ]]; then
  CMD="${CMD} --show ${SHOW}"
  PREVIEW_ARGS+=(--show "${SHOW}")
fi
if [[ -n "${HIDE}" ]]; then
  CMD="${CMD} --hide ${HIDE}"
  PREVIEW_ARGS+=(--hide "${HIDE}")
fi
if [[ -n "${WARN_TOKENS}" ]]; then
  CMD="${CMD} --warn-tokens ${WARN_TOKENS}"
  PREVIEW_ARGS+=(--warn-tokens "${WARN_TOKENS}")
fi
if [[ "${COMPACT}" -eq 1 ]]; then
  CMD="${CMD} --compact"
  PREVIEW_ARGS+=(--compact)
fi

python3 - "${SETTINGS_FILE}" "${CMD}" "${PADDING}" "${STACK}" <<'PY'
import json, os, shutil, sys

path, cmd, padding_raw, stack_raw = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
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

status_cfg = {
    "type": "command",
    "command": cmd,
}
if padding_raw:
    try:
        status_cfg["padding"] = max(0, int(padding_raw))
    except ValueError:
        pass
if stack_raw == "1":
    status_cfg["stack_with_default"] = True

data["statusLine"] = status_cfg

with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")
os.chmod(path, 0o600)
PY

echo ""
echo "Installed agy-statusline -> ${TARGET_SCRIPT}"
echo ""
"${TARGET_SCRIPT}" "${PREVIEW_ARGS[@]}"
echo ""
echo "Next: run '/statusline enable' in agy or open a new agy session."
echo "Tip: preview styles/themes with '${TARGET_SCRIPT} --preview-styles' or '--preview-themes'"
