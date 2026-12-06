# agy-statusline

A clean, zero-dependency custom status line for **Google Antigravity CLI (`agy`)** showing live **Context Window** usage and **Quota** status right below the prompt.

```text
● Gemini 4 Neon (Medium)  ·  auto  ·  sandbox
├ Context  ━━━━━━━━━━━━━─────────  60%  312K / 524K  (Free 212K)
╰ Quota    Weekly 20% ◔ (3d 17h)  ·  5h 100% ● (5h)
```

## Features

- **Context Window bar**: Live progress bar with color thresholds (cyan `< 65%`, yellow `65–84%`, red `>= 85%`), used/total tokens, and remaining free tokens.
- **Model-aware Quota display**: Shows remaining quota percentage, ring indicator (`● ◕ ◑ ◔ ○`), and reset countdown. Automatically filters to the active model family (hides 3P buckets while using Gemini, and vice versa).
- **Agent telemetry**: Displays agent state icon, active model, cycle mode (`auto` / `plan` / `accept-edits`), sandbox badge, running subagents/tasks, queued inputs, Vim mode, and estimated session cost.
- **Responsive layout**: Adapts bar width and labels for narrow terminals (`< 70` / `< 80` cols).
- **Zero dependencies**: Pure Python 3 standard library (`Python 3.7+`), executes in ~25 ms.

## Quick Install

```bash
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash
```

Then run `/statusline enable` inside an active `agy` session or open a new session.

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

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --uninstall
```

Or run `/statusline delete` inside `agy` and remove `~/.gemini/antigravity-cli/statusline.py`.

## License

MIT
