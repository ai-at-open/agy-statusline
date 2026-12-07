# Contributing to agy-statusline

Thanks for your interest in contributing to **agy-statusline**!  
Bug fixes, new color themes (`--theme`), new layout styles (`--style`), installer improvements, and documentation updates are all welcome.

**agy-statusline**에 기여해 주셔서 감사합니다! 버그 수정, 새 컬러 테마(`--theme`), 새 레이아웃 스타일(`--style`), 설치 스크립트 개선, 문서 보완 모두 환영합니다.

## Design Principles

Please keep these core constraints in mind when submitting a PR:

1. **Zero external dependencies**: `statusline.py` must use only the **Python 3.7+ standard library** (no `pip` packages, no `jq`, no external binaries).
2. **Fast startup & rendering**: Keep execution well under ~50 ms so the `agy` prompt stays snappy.
3. **No Nerd Font required**: Standard Unicode glyphs and ANSI 256-color codes only, so it renders cleanly out of the box on macOS, Linux, and Windows terminals.
4. **Backward compatibility**: The default `--style tree --theme tokyo-night` output and existing CLI flags should stay stable.

## Quick Local Setup

```bash
git clone https://github.com/ai-at-open/agy-statusline.git
cd agy-statusline
```

Preview your changes locally without touching your installed config:

```bash
# Preview all layout styles
python3 statusline.py --preview-styles

# Preview all color themes
python3 statusline.py --preview-themes

# Preview a specific combination
python3 statusline.py --preview --style pill --theme nord
```

Run the test suite and syntax checks:

```bash
python3 -m py_compile statusline.py tests/test_statusline.py
python3 -m unittest discover -s tests -v
bash -n install.sh
```

## Adding a New Color Theme (`--theme`)

1. Add a new entry to `THEMES` in `statusline.py` with all palette keys (`text`, `sub`, `label`, `muted`, `cyan`, `blue`, `purple`, `green`, `yellow`, `orange`, `red`, `chip_bg`, `accent_bg`, `accent_fg`).
2. Verify it looks clean across styles (`python3 statusline.py --preview-styles --theme <your-theme>`).
3. Update `README.md` with the theme name and attach a terminal screenshot in your PR.

## Adding a New Layout Style (`--style`)

1. Add your style name to `STYLES` in `statusline.py`, implement `render_style_<name>(data, width, p)`, and wire it in `render()`.
2. Test both wide (`100+` cols) and narrow (`60` cols) terminals, plus missing/empty quota payloads.
3. Add or update unit tests in `tests/test_statusline.py`.
4. Attach a terminal screenshot in your PR.

## Pull Request Checklist

- [ ] Pure Python 3 standard library only (zero external dependencies).
- [ ] `python3 -m unittest discover -s tests -v` passes locally.
- [ ] `bash -n install.sh` passes (if `install.sh` was modified).
- [ ] Screenshot attached for any visual/style/theme changes.
- [ ] Keep PRs focused on one feature, theme, style, or bug fix.
