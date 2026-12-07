# agy-statusline

A clean, zero-dependency custom status line for **Google Antigravity CLI (`agy`)** showing live **Context Window** usage and **Quota** status right below the prompt.

Google Antigravity CLI (`agy`) 하단에 **실시간 컨텍스트 사용률**과 **남은 쿼터(5h / Weekly)**를 깔끔하게 표시해 주는 커스텀 상태바입니다.

![agy-statusline preview](./assets/preview.png)

## Quick Install / 1줄 설치

**macOS · Linux:**

```bash
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash
```

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.ps1 | iex
```

Or simply paste this into your `agy` chat / 또는 `agy` 채팅창에 그대로 붙여넣기:

```text
https://github.com/ai-at-open/agy-statusline 설치해줘
```

Then run `/statusline enable` in an active `agy` session, or start a new session.  
설치 후 실행 중인 `agy`에서 `/statusline enable`을 입력하거나 새 세션을 열면 바로 적용됩니다.

## Features

- **Context Window & Cache Telemetry**: Live progress bar with color thresholds (`< 65%` cyan, `65–84%` yellow, `>= 85%` red), used/total/free tokens, **prompt cache hit rate** (`cache 25%`), and a **customizable token warning badge** (`⚠ >200K`, configurable via `--warn-tokens 150k` or `off`).
- **Project & Git Branch (0 ms overhead)**: Displays the active workspace name and Git branch (`agy-statusline (main)`) by reading `.git/HEAD` directly without spawning `git`.
- **Model-aware Quota display**: Shows remaining quota percentage (or `remaining_amount` credits), ring indicator (`● ◕ ◑ ◔ ○`), and reset countdown. Automatically filters to the active model family (hides 3P buckets while using Gemini, and vice versa).
- **Agent telemetry**: Displays agent state icon, custom `@agent` name, active model, cycle mode (`auto` / `plan` / `accept-edits`), sandbox badge, running subagents/tasks, artifact count, queued inputs, Vim mode, optional conversation title, and estimated session cost.
- **Styles, Themes & Widgets**: Mix and match **5 layout styles** (`tree`, `box`, `pill`, `retro`, `compact`), **7 color themes** + `auto`, and widget toggles (`--show` / `--hide`).
- **Responsive & Zero dependencies**: Adapts gracefully for narrow terminals (`< 70` / `< 80` cols), pure Python 3 standard library, executes in ~20 ms.

## Styles & Themes / 스타일 컨셉 및 테마

Default is `--style tree --theme tokyo-night`. You can freely combine any **layout style** with any **color theme**.

### Layout Styles (`--style`)

#### `tree` (default)
Clean 3-line tree guide (`●` / `├` / `╰`).
![tree style](./assets/style-tree.png)

#### `box`
Rounded card dashboard (`╭─ ... ╮` / `│ ... │` / `╰───╯`).
![box style](./assets/style-box.png)

#### `pill`
Modern ANSI chip/HUD badges (no Nerd Font needed).
![pill style](./assets/style-pill.png)

#### `retro`
Terminal block gauge (`[████░░░░]`) with `//` separators.
![retro style](./assets/style-retro.png)

#### `compact`
Ultra-minimal single line.
![compact style](./assets/style-compact.png)

### Color Themes (`--theme`)

`tokyo-night` (default), `catppuccin`, `dracula`, `nord`, `gruvbox`, `light`, `mono`, `auto` (matches `agy`'s `colorScheme`).

**Install with your preferred style & theme:**

```bash
# Example: rounded box card + Catppuccin palette
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --style box --theme catppuccin

# Example: modern HUD pills + Nord palette
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --style pill --theme nord
```

Or edit `statusLine.command` in `~/.gemini/antigravity-cli/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "~/.gemini/antigravity-cli/statusline.py --style box --theme catppuccin"
  }
}
```

Environment variables are also supported: `AGY_STATUSLINE_STYLE`, `AGY_STATUSLINE_THEME`, `AGY_STATUSLINE_SHOW`, `AGY_STATUSLINE_HIDE`, `AGY_STATUSLINE_WARN_TOKENS`, `AGY_STATUSLINE_COMPACT=1`.

### Widgets, Warning Threshold & Official `statusLine` Options

Customize what appears without bloating your prompt:

```bash
# Custom context warning threshold (default: 200k; use '0' or 'off' to disable)
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --warn-tokens 150k

# Toggle widgets (default: git,cache,warn,artifacts,cost,quota | opt-in: title)
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --show title --hide cost

# Add top padding (great for box/pill) or stack below the built-in status line
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --style box --padding 1 --stack
```

## Local Preview & Testing / 로컬 테스트

```bash
# Preview all 5 layout styles at once
~/.gemini/antigravity-cli/statusline.py --preview-styles

# Preview all 7 color themes at once
~/.gemini/antigravity-cli/statusline.py --preview-themes

# Mix and match any style + theme
~/.gemini/antigravity-cli/statusline.py --preview --style pill --theme dracula
```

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
# macOS · Linux
curl -fsSL https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.sh | bash -s -- --uninstall
```

```powershell
# Windows (PowerShell)
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/ai-at-open/agy-statusline/main/install.ps1))) -Uninstall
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

## Contributing / 기여하기

Contributions are welcome — new layout styles (`--style`), color themes (`--theme`), installer improvements, and bug fixes!  
See [CONTRIBUTING.md](./CONTRIBUTING.md) for local setup, design principles, and test commands.

## License

MIT
