# agy-statusline

A clean, zero-dependency custom status line for **Google Antigravity CLI (`agy`)** showing live **Context Window** usage and **Quota** status right below the prompt.

Google Antigravity CLI (`agy`) 하단에 **실시간 컨텍스트 사용률**과 **남은 쿼터(5h / Weekly)**를 깔끔하게 표시해 주는 커스텀 상태바입니다.

![agy-statusline preview](./assets/preview.png)

## Quick Install / 1줄 설치 (macOS · Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash
```

Or simply paste this into your `agy` chat / 또는 `agy` 채팅창에 그대로 붙여넣기:

```text
https://github.com/ai-at-open/agy-statusline 설치해줘
```

Then run `/statusline enable` in an active `agy` session, or start a new session.  
설치 후 실행 중인 `agy`에서 `/statusline enable`을 입력하거나 새 세션을 열면 바로 적용됩니다.

## Features

- **Context Window bar**: Live progress bar with color thresholds (cyan `< 65%`, yellow `65–84%`, red `>= 85%`), used/total tokens, and remaining free tokens.
- **Model-aware Quota display**: Shows remaining quota percentage, ring indicator (`● ◕ ◑ ◔ ○`), and reset countdown. Automatically filters to the active model family (hides 3P buckets while using Gemini, and vice versa).
- **Agent telemetry**: Displays agent state icon, active model, cycle mode (`auto` / `plan` / `accept-edits`), sandbox badge, running subagents/tasks, queued inputs, Vim mode, and estimated session cost.
- **Responsive layout**: Adapts bar width and labels for narrow terminals (`< 70` / `< 80` cols).
- **Zero dependencies**: Pure Python 3 standard library (`Python 3.7+`), executes in ~25 ms.

## Manual Install

1. Copy `statusline.py` to `~/.gemini/antigravity-cli/statusline.py` and make it executable:
   ```bash
   chmod +x ~/.gemini/antigravity-cli/statusline.py
   ```
2. Add `statusLine` to `~/.gemini/antigravity-cli/settings.json`:
   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "~/.gemini/antigravity-cli/statusline.py"
     }
   }
   ```

## Uninstall / 삭제 및 원복

**1-line uninstall / 1줄 완전 삭제:**

```bash
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --uninstall
```

**Temporarily disable / 잠시 끄기 (설정 유지):**
- Run `/statusline disable` inside `agy` (re-enable anytime with `/statusline enable`).
- `agy` 안에서 `/statusline disable` 입력 (다시 켤 때는 `/statusline enable`).

**Manual uninstall / 수동 삭제:**
1. Run `/statusline delete` inside `agy` (removes `statusLine` from `~/.gemini/antigravity-cli/settings.json`).
2. Delete the script:
   ```bash
   rm -f ~/.gemini/antigravity-cli/statusline.py
   ```

## License

MIT
