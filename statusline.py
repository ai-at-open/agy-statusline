#!/usr/bin/env python3
"""Custom Antigravity CLI (agy) status line: clean Context Window + Quota UI."""

from __future__ import annotations

import json
import os
import re
import sys

RESET = "\033[0m"
BOLD = "\033[1m"
ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def _fg(code: int) -> str:
    return f"\033[38;5;{code}m"


def _bg(code: int) -> str:
    return f"\033[48;5;{code}m"


def vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


# Curated ANSI 256-color palettes (default: tokyo-night)
THEMES: dict[str, dict[str, str]] = {
    "tokyo-night": {
        "text": _fg(253),
        "sub": _fg(247),
        "label": _fg(243),
        "muted": _fg(239),
        "cyan": _fg(117),
        "blue": _fg(111),
        "purple": _fg(141),
        "green": _fg(114),
        "yellow": _fg(221),
        "orange": _fg(215),
        "red": _fg(203),
        "chip_bg": _bg(237),
        "accent_bg": _bg(60),
        "accent_fg": _fg(255),
    },
    "catppuccin": {
        "text": _fg(189),
        "sub": _fg(146),
        "label": _fg(103),
        "muted": _fg(60),
        "cyan": _fg(116),
        "blue": _fg(111),
        "purple": _fg(183),
        "green": _fg(151),
        "yellow": _fg(223),
        "orange": _fg(216),
        "red": _fg(211),
        "chip_bg": _bg(237),
        "accent_bg": _bg(61),
        "accent_fg": _fg(255),
    },
    "dracula": {
        "text": _fg(255),
        "sub": _fg(146),
        "label": _fg(61),
        "muted": _fg(239),
        "cyan": _fg(117),
        "blue": _fg(141),
        "purple": _fg(212),
        "green": _fg(84),
        "yellow": _fg(228),
        "orange": _fg(215),
        "red": _fg(203),
        "chip_bg": _bg(237),
        "accent_bg": _bg(98),
        "accent_fg": _fg(255),
    },
    "nord": {
        "text": _fg(254),
        "sub": _fg(146),
        "label": _fg(67),
        "muted": _fg(239),
        "cyan": _fg(109),
        "blue": _fg(110),
        "purple": _fg(139),
        "green": _fg(108),
        "yellow": _fg(222),
        "orange": _fg(173),
        "red": _fg(167),
        "chip_bg": _bg(237),
        "accent_bg": _bg(67),
        "accent_fg": _fg(255),
    },
    "gruvbox": {
        "text": _fg(223),
        "sub": _fg(246),
        "label": _fg(243),
        "muted": _fg(239),
        "cyan": _fg(108),
        "blue": _fg(109),
        "purple": _fg(175),
        "green": _fg(142),
        "yellow": _fg(214),
        "orange": _fg(208),
        "red": _fg(167),
        "chip_bg": _bg(237),
        "accent_bg": _bg(95),
        "accent_fg": _fg(223),
    },
    "light": {
        "text": _fg(235),
        "sub": _fg(240),
        "label": _fg(244),
        "muted": _fg(250),
        "cyan": _fg(30),
        "blue": _fg(25),
        "purple": _fg(91),
        "green": _fg(28),
        "yellow": _fg(136),
        "orange": _fg(166),
        "red": _fg(160),
        "chip_bg": _bg(254),
        "accent_bg": _bg(25),
        "accent_fg": _fg(255),
    },
    "mono": {
        "text": _fg(255),
        "sub": _fg(249),
        "label": _fg(244),
        "muted": _fg(239),
        "cyan": _fg(252),
        "blue": _fg(250),
        "purple": _fg(250),
        "green": _fg(252),
        "yellow": _fg(254),
        "orange": _fg(254),
        "red": _fg(255),
        "chip_bg": _bg(237),
        "accent_bg": _bg(242),
        "accent_fg": _fg(255),
    },
}

STYLES = ("tree", "box", "pill", "retro", "compact")
DEFAULT_THEME = "tokyo-night"
DEFAULT_STYLE = "tree"
DEFAULT_WARN_TOKENS = 200_000
DEFAULT_WIDGETS = frozenset({"git", "cache", "warn", "artifacts", "cost", "quota"})
ALL_WIDGETS = frozenset({"git", "cache", "warn", "artifacts", "cost", "quota", "title"})

SAMPLE_PAYLOAD = {
    "model": {"display_name": "Gemini 4 Neon (Medium)"},
    "agent_state": "idle",
    "cycle_mode": "auto",
    "workspace": {"current_dir": "/projects/agy-statusline", "project_dir": "/projects/agy-statusline"},
    "vcs": {"type": "git", "branch": "main"},
    "context_window": {
        "context_window_size": 1048576,
        "used_percentage": 18.4,
        "current_usage": {
            "input_tokens": 63382,
            "output_tokens": 346,
            "cache_creation_input_tokens": 0,
            "cache_read_input_tokens": 20857,
        },
    },
    "quota": {
        "gemini-5h": {"remaining_fraction": 0.77, "reset_in_seconds": 16140},
        "gemini-weekly": {"remaining_fraction": 0.71, "reset_in_seconds": 565200},
    },
    "terminal_width": 100,
}


def detect_agy_theme() -> str:
    """Map ~/.gemini/antigravity-cli/settings.json colorScheme to a built-in theme."""
    settings_path = os.path.expanduser("~/.gemini/antigravity-cli/settings.json")
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            scheme = str(json.load(f).get("colorScheme") or "").lower()
    except Exception:
        return DEFAULT_THEME

    if not scheme:
        return DEFAULT_THEME
    if "catppuccin" in scheme:
        return "catppuccin"
    if "dracula" in scheme:
        return "dracula"
    if "nord" in scheme:
        return "nord"
    if "gruvbox" in scheme:
        return "gruvbox"
    if "light" in scheme or "latte" in scheme or "day" in scheme:
        return "light"
    if "mono" in scheme:
        return "mono"
    return DEFAULT_THEME


def resolve_palette(theme_name: str | None) -> tuple[str, dict[str, str]]:
    raw = (theme_name or os.environ.get("AGY_STATUSLINE_THEME") or DEFAULT_THEME).strip().lower()
    if raw == "auto":
        raw = detect_agy_theme()
    if raw not in THEMES:
        raw = DEFAULT_THEME
    return raw, THEMES[raw]


def resolve_style(style_name: str | None, compact: bool) -> str:
    if compact:
        return "compact"
    raw = (style_name or os.environ.get("AGY_STATUSLINE_STYLE") or DEFAULT_STYLE).strip().lower()
    if raw not in STYLES:
        return DEFAULT_STYLE
    return raw


def parse_token_threshold(raw: str | int | float | None) -> int:
    """Parse token threshold like '200k', '1.5m', '150000', or '0'/'off' to disable."""
    if raw is None:
        raw = os.environ.get("AGY_STATUSLINE_WARN_TOKENS")
    if raw is None:
        return DEFAULT_WARN_TOKENS
    if isinstance(raw, (int, float)):
        return max(0, int(raw))
    text = str(raw).strip().lower().replace(",", "").replace("_", "")
    if not text:
        return DEFAULT_WARN_TOKENS
    if text in ("0", "off", "none", "false", "disable", "disabled"):
        return 0
    mult = 1
    if text.endswith("k"):
        mult = 1_000
        text = text[:-1]
    elif text.endswith("m"):
        mult = 1_000_000
        text = text[:-1]
    try:
        val = float(text)
    except ValueError:
        return DEFAULT_WARN_TOKENS
    return max(0, int(round(val * mult)))


def resolve_widgets(show: str | None = None, hide: str | None = None) -> set[str]:
    widgets = set(DEFAULT_WIDGETS)
    raw_show = show if show is not None else os.environ.get("AGY_STATUSLINE_SHOW", "")
    raw_hide = hide if hide is not None else os.environ.get("AGY_STATUSLINE_HIDE", "")

    for item in str(raw_show).split(","):
        name = item.strip().lower()
        if not name:
            continue
        if name == "all":
            widgets.update(ALL_WIDGETS)
        elif name in ALL_WIDGETS:
            widgets.add(name)

    for item in str(raw_hide).split(","):
        name = item.strip().lower()
        if not name:
            continue
        if name == "all":
            widgets.clear()
        else:
            widgets.discard(name)

    return widgets


def read_git_branch(start_dir: str) -> str | None:
    """Read current Git branch directly from .git/HEAD without spawning git."""
    if not start_dir:
        return None
    cur = os.path.abspath(start_dir)
    for _ in range(16):
        git_path = os.path.join(cur, ".git")
        head_path = None
        if os.path.isdir(git_path):
            head_path = os.path.join(git_path, "HEAD")
        elif os.path.isfile(git_path):
            try:
                with open(git_path, "r", encoding="utf-8") as f:
                    first = f.readline().strip()
                if first.startswith("gitdir:"):
                    target = first[7:].strip()
                    if not os.path.isabs(target):
                        target = os.path.normpath(os.path.join(cur, target))
                    head_path = os.path.join(target, "HEAD")
            except OSError:
                return None

        if head_path and os.path.isfile(head_path):
            try:
                with open(head_path, "r", encoding="utf-8") as f:
                    ref = f.readline().strip()
            except OSError:
                return None
            if ref.startswith("ref: refs/heads/"):
                branch = ref[16:]
            elif ref.startswith("ref: "):
                branch = ref[5:].rsplit("/", 1)[-1]
            elif len(ref) >= 7:
                branch = ref[:7]
            else:
                return None
            return branch if len(branch) <= 24 else f"{branch[:21]}…"

        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None


def resolve_project_and_branch(data: dict) -> str | None:
    ws = data.get("workspace") or {}
    cur_dir = ws.get("current_dir") or ws.get("project_dir") or data.get("cwd") or ""
    project = ""
    if cur_dir:
        norm = os.path.normpath(str(cur_dir))
        base = os.path.basename(norm)
        if base and base not in (".", os.sep):
            project = base if len(base) <= 24 else f"{base[:21]}…"

    vcs = data.get("vcs") or {}
    branch = vcs.get("branch")
    if not branch and cur_dir and (not vcs or vcs.get("type") == "git"):
        if os.path.isdir(str(cur_dir)):
            branch = read_git_branch(str(cur_dir))

    if project and branch:
        return f"{project} ({branch})"
    if project:
        return project
    if branch:
        return f"({branch})"
    return None


def compute_cache_hit_pct(data: dict) -> float | None:
    cw = data.get("context_window") or {}
    usage = cw.get("current_usage") or {}
    cache_read = usage.get("cache_read_input_tokens") or 0
    if not isinstance(cache_read, (int, float)) or cache_read <= 0:
        return None
    inp = usage.get("input_tokens") or 0
    cache_create = usage.get("cache_creation_input_tokens") or 0
    denom = float(inp) + float(cache_read) + float(cache_create)
    if denom <= 0:
        return None
    return max(0.0, min(100.0, (float(cache_read) / denom) * 100.0))


def compute_used_tokens(data: dict) -> float:
    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if size > 0 and isinstance(used_pct, (int, float)):
        return float(size) * (float(used_pct) / 100.0)
    return float((cw.get("total_input_tokens") or 0) + (cw.get("total_output_tokens") or 0))


def compute_warn_badge(
    data: dict, warn_tokens: int, widgets: set[str], p: dict[str, str]
) -> tuple[str, str] | None:
    if "warn" not in widgets or warn_tokens <= 0:
        return None
    used_tokens = compute_used_tokens(data)
    exceeded = used_tokens >= warn_tokens or (
        warn_tokens == DEFAULT_WARN_TOKENS and bool(data.get("exceeds_200k_tokens"))
    )
    if not exceeded:
        return None
    return (p["red"], f"⚠ >{fmt_tokens(warn_tokens)}")


def fmt_tokens(n: float) -> str:
    if n >= 1_000_000:
        val = n / 1_000_000
        return f"{val:.1f}M" if val < 10 else f"{val:.0f}M"
    if n >= 1_000:
        val = n / 1_000
        return f"{val:.1f}K" if val < 100 else f"{val:.0f}K"
    return str(int(round(n)))


def fmt_duration(seconds: int | float | None) -> str:
    if seconds is None or seconds <= 0:
        return ""
    s = int(seconds)
    days, rem = divmod(s, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hours}h" if hours > 0 else f"{days}d"
    if hours > 0:
        return f"{hours}h {mins}m" if mins > 0 else f"{hours}h"
    return f"{max(1, mins)}m"


def quota_ring(fraction: float) -> str:
    if fraction >= 0.875:
        return "●"
    if fraction >= 0.625:
        return "◕"
    if fraction >= 0.375:
        return "◑"
    if fraction >= 0.05:
        return "◔"
    return "○"


def usage_color(used_pct: float, p: dict[str, str]) -> str:
    if used_pct >= 85:
        return p["red"]
    if used_pct >= 65:
        return p["yellow"]
    return p["cyan"]


def quota_color(left_pct: float, p: dict[str, str]) -> str:
    if left_pct <= 15:
        return p["red"]
    if left_pct <= 35:
        return p["yellow"]
    return p["green"]


def state_visual(data: dict, p: dict[str, str]) -> tuple[str, str]:
    state = (data.get("agent_state") or "idle").lower()
    state_map = {
        "idle": (p["green"], "●"),
        "working": (p["cyan"], "◉"),
        "tool_use": (p["blue"], "⚙"),
        "reviewing": (p["yellow"], "◈"),
        "error": (p["red"], "✖"),
        "initializing": (p["sub"], "◌"),
        "authenticating": (p["yellow"], "◌"),
    }
    return state_map.get(state, (p["sub"], "●"))


def render_bar(
    used_pct: float,
    p: dict[str, str],
    width: int = 20,
    fill_ch: str = "━",
    empty_ch: str = "─",
) -> str:
    clamped = max(0.0, min(100.0, used_pct))
    filled = int(round(width * clamped / 100.0))
    empty = max(0, width - filled)
    color = usage_color(clamped, p)
    return f"{color}{fill_ch * filled}{p['muted']}{empty_ch * empty}{RESET}"


def collect_meta_badges(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str] | None = None,
    warn_tokens: int = DEFAULT_WARN_TOKENS,
) -> list[tuple[str, str]]:
    """Return list of (color, label) badges for active telemetry."""
    active = DEFAULT_WIDGETS if widgets is None else widgets
    badges: list[tuple[str, str]] = []

    agent = data.get("agent") or {}
    if agent.get("name"):
        badges.append((p["purple"], f"@{agent['name']}"))

    cycle_mode = data.get("cycle_mode")
    if cycle_mode:
        badges.append((p["purple"] if cycle_mode == "plan" else p["blue"], str(cycle_mode)))

    if "git" in active and width >= 75:
        proj_git = resolve_project_and_branch(data)
        if proj_git:
            badges.append((p["sub"], proj_git))

    warn_badge = compute_warn_badge(data, warn_tokens, active, p)
    if warn_badge:
        badges.append(warn_badge)

    if "cache" in active and width >= 80:
        cache_pct = compute_cache_hit_pct(data)
        if cache_pct is not None:
            badges.append((p["cyan"], f"cache {cache_pct:.0f}%"))

    sandbox = data.get("sandbox") or {}
    if sandbox.get("enabled"):
        badges.append((p["green"], "sandbox"))

    subagents = data.get("subagents") or []
    running_subs = sum(1 for s in subagents if s.get("status") == "running")
    if running_subs:
        badges.append((p["cyan"], f"{running_subs} subagent{'s' if running_subs > 1 else ''}"))

    task_count = data.get("task_count") or 0
    if task_count:
        badges.append((p["yellow"], f"{task_count} task{'s' if task_count > 1 else ''}"))

    if "artifacts" in active:
        artifact_count = data.get("artifact_count") or 0
        if artifact_count:
            badges.append((p["sub"], f"{artifact_count} artifact{'s' if artifact_count > 1 else ''}"))

    pending = data.get("pending_input_count") or 0
    if pending:
        badges.append((p["orange"], f"{pending} queued"))

    if data.get("tool_confirmation_pending"):
        badges.append((p["yellow"], "confirm"))

    vim = data.get("vim") or {}
    if vim.get("mode"):
        badges.append((p["purple"], f"VIM:{vim['mode']}"))

    if "title" in active and width >= 85:
        title = str(data.get("conversation_title") or "").strip()
        if title:
            short_title = title if len(title) <= 24 else f"{title[:21]}…"
            badges.append((p["label"], f'"{short_title}"'))

    if "cost" in active and width >= 75:
        cost = data.get("cost") or {}
        total_usd = cost.get("total_usd")
        if isinstance(total_usd, (int, float)) and total_usd > 0:
            badges.append((p["sub"], f"${total_usd:.2f}"))

    return badges


def render_header(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str] | None = None,
    warn_tokens: int = DEFAULT_WARN_TOKENS,
) -> str:
    st_color, st_icon = state_visual(data, p)
    model = data.get("model") or {}
    model_name = model.get("display_name") or model.get("id") or "No model"

    parts = [f"{st_color}{st_icon}{RESET} {BOLD}{p['text']}{model_name}{RESET}"]
    for col, text in collect_meta_badges(data, width, p, widgets=widgets, warn_tokens=warn_tokens):
        parts.append(f"{col}{text}{RESET}")

    sep = f"  {p['muted']}·{RESET}  "
    return sep.join(parts)


def render_context(data: dict, width: int, p: dict[str, str]) -> str:
    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_pct = 0.0

    bar_w = 22 if width >= 90 else (16 if width >= 70 else 10)
    bar = render_bar(used_pct, p, bar_w)
    pct_color = usage_color(used_pct, p)
    pct_text = f"{used_pct:.0f}%" if (used_pct >= 10 or used_pct == 0) else f"{used_pct:.1f}%"
    pct_str = f"{pct_color}{BOLD}{pct_text}{RESET}"

    if size > 0:
        used_tokens = size * (used_pct / 100.0)
        free_tokens = max(0.0, size - used_tokens)
        if width >= 80:
            detail = (
                f"{p['text']}{fmt_tokens(used_tokens)}{RESET}"
                f"{p['label']} / {fmt_tokens(size)}{RESET}"
                f"  {p['muted']}({p['label']}Free {fmt_tokens(free_tokens)}{p['muted']}){RESET}"
            )
        else:
            detail = f"{p['sub']}{fmt_tokens(used_tokens)}/{fmt_tokens(size)}{RESET}"
    else:
        total = (cw.get("total_input_tokens") or 0) + (cw.get("total_output_tokens") or 0)
        detail = f"{p['sub']}{fmt_tokens(total)} tok{RESET}" if total > 0 else f"{p['label']}ready{RESET}"

    label = f"{p['label']}Context{RESET}" if width >= 70 else f"{p['label']}Ctx{RESET}"
    return f"{label}  {bar}  {pct_str}  {detail}"


def bucket_family(bucket_id: str) -> str:
    low = bucket_id.lower()
    if low.startswith("3p") or "claude" in low or "gpt" in low:
        return "3p"
    if "gemini" in low or low.startswith("1p"):
        return "gemini"
    return "other"


def short_bucket_label(bucket_id: str, include_family: bool) -> str:
    tokens = bucket_id.replace("_", "-").split("-")
    fam = bucket_family(bucket_id)
    rest = [t for t in tokens if t.lower() not in ("gemini", "1p", "3p")]
    period = " ".join(
        t.lower() if (t.lower().endswith("h") and t[:-1].isdigit()) else t.capitalize()
        for t in rest
    ) or bucket_id
    if include_family:
        prefix = "Claude/GPT" if fam == "3p" else ("Gemini" if fam == "gemini" else "")
        return f"{prefix} {period}".strip()
    return period


def filter_quota_buckets(data: dict) -> list[tuple[str, dict]]:
    quota = data.get("quota")
    if not isinstance(quota, dict) or not quota:
        return []

    model = data.get("model") or {}
    model_name = (model.get("display_name") or model.get("id") or "").lower()
    active_is_3p = any(k in model_name for k in ("claude", "gpt", "o1", "o3", "o4"))

    filtered = []
    for bucket_id, info in quota.items():
        if not isinstance(info, dict) or info.get("disabled"):
            continue
        fam = bucket_family(bucket_id)
        if active_is_3p and fam == "gemini":
            continue
        if not active_is_3p and fam == "3p":
            continue
        filtered.append((bucket_id, info))
    return filtered


def render_quota(data: dict, width: int, p: dict[str, str]) -> str | None:
    filtered = filter_quota_buckets(data)
    if not filtered:
        return None

    items = []
    for bucket_id, info in filtered:
        frac = info.get("remaining_fraction")
        amount = info.get("remaining_amount")
        reset_s = fmt_duration(info.get("reset_in_seconds"))
        name = short_bucket_label(bucket_id, include_family=False)

        if isinstance(frac, (int, float)):
            left_pct = max(0.0, min(100.0, frac * 100.0))
            col = quota_color(left_pct, p)
            ring = quota_ring(frac)
            reset_part = f" {p['label']}({reset_s}){RESET}" if reset_s and width >= 75 else ""
            items.append(
                f"{p['sub']}{name}{RESET} {col}{BOLD}{left_pct:.0f}%{RESET} {col}{ring}{RESET}{reset_part}"
            )
        elif amount is not None:
            reset_part = f" {p['label']}({reset_s}){RESET}" if reset_s and width >= 75 else ""
            items.append(f"{p['sub']}{name}{RESET} {p['green']}{BOLD}{amount}{RESET}{reset_part}")

    if not items:
        return None

    label = f"{p['label']}Quota  {RESET}" if width >= 70 else f"{p['label']}Qta{RESET}"
    sep = f"  {p['muted']}·{RESET}  "
    return f"{label}  {sep.join(items)}"


def render_style_tree(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str],
    warn_tokens: int,
) -> str:
    header_line = render_header(data, width, p, widgets=widgets, warn_tokens=warn_tokens)
    context_line = render_context(data, width, p)
    quota_line = render_quota(data, width, p) if "quota" in widgets else None

    if quota_line:
        lines = [
            header_line,
            f"{p['muted']}├{RESET} {context_line}",
            f"{p['muted']}╰{RESET} {quota_line}",
        ]
    else:
        lines = [
            header_line,
            f"{p['muted']}╰{RESET} {context_line}",
        ]
    return "\n".join(lines) + "\n"


def render_style_box(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str],
    warn_tokens: int,
) -> str:
    """Clean rounded card/box dashboard."""
    inner_max = max(44, width - 4)
    header_line = render_header(data, inner_max, p, widgets=widgets, warn_tokens=warn_tokens)
    context_line = render_context(data, inner_max, p)
    quota_line = render_quota(data, inner_max, p) if "quota" in widgets else None

    body = [context_line]
    if quota_line:
        body.append(quota_line)

    content_w = max([vis_len(header_line) + 2] + [vis_len(row) for row in body])
    box_w = min(inner_max, content_w + 2)

    top_fill = max(1, box_w - vis_len(header_line) - 3)
    top = f"{p['muted']}╭─{RESET} {header_line} {p['muted']}{'─' * top_fill}╮{RESET}"

    rows = [top]
    for row in body:
        pad = max(0, box_w - vis_len(row) - 1)
        rows.append(f"{p['muted']}│{RESET} {row}{' ' * pad}{p['muted']}│{RESET}")
    rows.append(f"{p['muted']}╰{'─' * box_w}╯{RESET}")
    return "\n".join(rows) + "\n"


def render_style_pill(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str],
    warn_tokens: int,
) -> str:
    """Modern ANSI background chip/HUD style (no Nerd Font needed)."""
    st_color, st_icon = state_visual(data, p)
    model = data.get("model") or {}
    model_name = model.get("display_name") or model.get("id") or "No model"

    row1 = [f"{p['accent_bg']}{st_color} {st_icon} {BOLD}{p['accent_fg']}{model_name} {RESET}"]
    for col, text in collect_meta_badges(data, width, p, widgets=widgets, warn_tokens=warn_tokens):
        row1.append(f"{p['chip_bg']}{col} {text} {RESET}")

    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_pct = 0.0
    bar_w = 14 if width >= 90 else 10
    bar = render_bar(used_pct, p, bar_w, fill_ch="█", empty_ch="░")
    pct_color = usage_color(used_pct, p)
    pct_text = f"{used_pct:.0f}%" if (used_pct >= 10 or used_pct == 0) else f"{used_pct:.1f}%"

    ctx_chip = (
        f"{p['chip_bg']}{p['label']} CTX {bar}{p['chip_bg']} {pct_color}{BOLD}{pct_text} {RESET}"
    )
    if size > 0 and width >= 85:
        used_tokens = size * (used_pct / 100.0)
        ctx_chip = (
            f"{p['chip_bg']}{p['label']} CTX {bar}{p['chip_bg']} {pct_color}{BOLD}{pct_text}"
            f"{RESET}{p['chip_bg']} {p['sub']}{fmt_tokens(used_tokens)}/{fmt_tokens(size)} {RESET}"
        )

    row2 = [ctx_chip]
    if "quota" in widgets:
        for bucket_id, info in filter_quota_buckets(data):
            frac = info.get("remaining_fraction")
            amount = info.get("remaining_amount")
            name = short_bucket_label(bucket_id, include_family=False)
            reset_s = fmt_duration(info.get("reset_in_seconds"))
            reset_part = f" {p['label']}{reset_s}" if reset_s and width >= 90 else ""
            if isinstance(frac, (int, float)):
                left_pct = max(0.0, min(100.0, frac * 100.0))
                col = quota_color(left_pct, p)
                row2.append(
                    f"{p['chip_bg']}{p['sub']} {name} {col}{BOLD}{left_pct:.0f}%{RESET}"
                    f"{p['chip_bg']}{reset_part} {RESET}"
                )
            elif amount is not None:
                row2.append(
                    f"{p['chip_bg']}{p['sub']} {name} {p['green']}{BOLD}{amount}{RESET}"
                    f"{p['chip_bg']}{reset_part} {RESET}"
                )

    return " ".join(row1) + "\n" + " ".join(row2) + "\n"


def render_style_retro(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str],
    warn_tokens: int,
) -> str:
    """Retro terminal / cyberpunk ASCII-block HUD."""
    st_color, st_icon = state_visual(data, p)
    model = data.get("model") or {}
    model_name = model.get("display_name") or model.get("id") or "No model"

    head_parts = [f"{p['cyan']}▸{RESET} {st_color}{st_icon}{RESET} {BOLD}{p['text']}{model_name}{RESET}"]
    for col, text in collect_meta_badges(data, width, p, widgets=widgets, warn_tokens=warn_tokens):
        head_parts.append(f"{col}{text.upper()}{RESET}")
    line1 = f" {p['muted']}//{RESET} ".join(head_parts)

    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_pct = 0.0
    bar_w = 18 if width >= 90 else 12
    bar = render_bar(used_pct, p, bar_w, fill_ch="█", empty_ch="░")
    pct_color = usage_color(used_pct, p)
    pct_text = f"{used_pct:.0f}%" if (used_pct >= 10 or used_pct == 0) else f"{used_pct:.1f}%"

    ctx_detail = ""
    if size > 0:
        used_tokens = size * (used_pct / 100.0)
        free_tokens = max(0.0, size - used_tokens)
        ctx_detail = f" {p['text']}{fmt_tokens(used_tokens)}{p['label']}/{fmt_tokens(size)} FREE:{fmt_tokens(free_tokens)}{RESET}"

    line2 = f"{p['label']}CTX{RESET} {p['muted']}[{RESET}{bar}{p['muted']}]{RESET} {pct_color}{BOLD}{pct_text}{RESET}{ctx_detail}"

    q_items = []
    if "quota" in widgets:
        for bucket_id, info in filter_quota_buckets(data):
            frac = info.get("remaining_fraction")
            amount = info.get("remaining_amount")
            name = short_bucket_label(bucket_id, include_family=False).upper()
            reset_s = fmt_duration(info.get("reset_in_seconds"))
            reset_part = f" {p['label']}@{reset_s}{RESET}" if reset_s and width >= 75 else ""
            if isinstance(frac, (int, float)):
                left_pct = max(0.0, min(100.0, frac * 100.0))
                col = quota_color(left_pct, p)
                q_items.append(f"{p['sub']}{name}:{RESET}{col}{BOLD}{left_pct:.0f}%{RESET}{reset_part}")
            elif amount is not None:
                q_items.append(f"{p['sub']}{name}:{RESET}{p['green']}{BOLD}{amount}{RESET}{reset_part}")

    if q_items:
        line3 = f"{p['label']}QTA{RESET} " + f" {p['muted']}//{RESET} ".join(q_items)
        return f"{line1}\n{line2}\n{line3}\n"
    return f"{line1}\n{line2}\n"


def render_style_compact(
    data: dict,
    width: int,
    p: dict[str, str],
    widgets: set[str],
    warn_tokens: int,
) -> str:
    """Single-line ultra-minimal status line."""
    st_color, st_icon = state_visual(data, p)
    model = data.get("model") or {}
    model_name = model.get("display_name") or model.get("id") or "No model"
    parts = [f"{st_color}{st_icon}{RESET} {BOLD}{p['text']}{model_name}{RESET}"]

    cycle_mode = data.get("cycle_mode")
    if cycle_mode:
        mode_color = p["purple"] if cycle_mode == "plan" else p["blue"]
        parts.append(f"{mode_color}{cycle_mode}{RESET}")

    if "git" in widgets and width >= 110:
        proj_git = resolve_project_and_branch(data)
        if proj_git:
            parts.append(f"{p['sub']}{proj_git}{RESET}")

    warn_badge = compute_warn_badge(data, warn_tokens, widgets, p)
    if warn_badge:
        parts.append(f"{warn_badge[0]}{BOLD}{warn_badge[1]}{RESET}")

    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_pct = 0.0
    bar = render_bar(used_pct, p, 10 if width >= 90 else 8)
    pct_color = usage_color(used_pct, p)
    pct_text = f"{used_pct:.0f}%" if (used_pct >= 10 or used_pct == 0) else f"{used_pct:.1f}%"
    ctx_part = f"{p['label']}Ctx{RESET} {bar} {pct_color}{BOLD}{pct_text}{RESET}"
    if size > 0 and width >= 100:
        used_tokens = size * (used_pct / 100.0)
        ctx_part += f" {p['label']}({fmt_tokens(used_tokens)}/{fmt_tokens(size)}){RESET}"
    parts.append(ctx_part)

    if "cache" in widgets and width >= 120:
        cache_pct = compute_cache_hit_pct(data)
        if cache_pct is not None:
            parts.append(f"{p['cyan']}cache {cache_pct:.0f}%{RESET}")

    if "quota" in widgets:
        for bucket_id, info in filter_quota_buckets(data):
            frac = info.get("remaining_fraction")
            amount = info.get("remaining_amount")
            name = short_bucket_label(bucket_id, include_family=False)
            if isinstance(frac, (int, float)):
                left_pct = max(0.0, min(100.0, frac * 100.0))
                col = quota_color(left_pct, p)
                parts.append(f"{p['sub']}{name}{RESET} {col}{BOLD}{left_pct:.0f}%{RESET} {col}{quota_ring(frac)}{RESET}")
            elif amount is not None:
                parts.append(f"{p['sub']}{name}{RESET} {p['green']}{BOLD}{amount}{RESET}")

    sep = f" {p['muted']}·{RESET} "
    return sep.join(parts) + "\n"


def render(
    data: dict,
    theme_name: str | None = None,
    style_name: str | None = None,
    compact: bool = False,
    show: str | None = None,
    hide: str | None = None,
    warn_tokens: str | int | float | None = None,
) -> str:
    _, p = resolve_palette(theme_name)
    style = resolve_style(style_name, compact)
    widgets = resolve_widgets(show=show, hide=hide)
    threshold = parse_token_threshold(warn_tokens)
    width = data.get("terminal_width") or 100

    if style == "box":
        return render_style_box(data, width, p, widgets, threshold)
    if style == "pill":
        return render_style_pill(data, width, p, widgets, threshold)
    if style == "retro":
        return render_style_retro(data, width, p, widgets, threshold)
    if style == "compact":
        return render_style_compact(data, width, p, widgets, threshold)
    return render_style_tree(data, width, p, widgets, threshold)


def parse_args(argv: list[str]) -> dict[str, object]:
    opts: dict[str, object] = {
        "theme": None,
        "style": None,
        "show": None,
        "hide": None,
        "warn_tokens": None,
        "compact": os.environ.get("AGY_STATUSLINE_COMPACT", "").strip().lower() in ("1", "true", "yes"),
        "preview": False,
        "preview_themes": False,
        "preview_styles": False,
        "list_themes": False,
        "list_styles": False,
        "list_widgets": False,
    }
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--theme" and i + 1 < len(argv):
            opts["theme"] = argv[i + 1]
            i += 2
            continue
        if arg.startswith("--theme="):
            opts["theme"] = arg.split("=", 1)[1]
        elif arg == "--style" and i + 1 < len(argv):
            opts["style"] = argv[i + 1]
            i += 2
            continue
        elif arg.startswith("--style="):
            opts["style"] = arg.split("=", 1)[1]
        elif arg == "--show" and i + 1 < len(argv):
            opts["show"] = argv[i + 1]
            i += 2
            continue
        elif arg.startswith("--show="):
            opts["show"] = arg.split("=", 1)[1]
        elif arg == "--hide" and i + 1 < len(argv):
            opts["hide"] = argv[i + 1]
            i += 2
            continue
        elif arg.startswith("--hide="):
            opts["hide"] = arg.split("=", 1)[1]
        elif arg == "--warn-tokens" and i + 1 < len(argv):
            opts["warn_tokens"] = argv[i + 1]
            i += 2
            continue
        elif arg.startswith("--warn-tokens="):
            opts["warn_tokens"] = arg.split("=", 1)[1]
        elif arg == "--compact":
            opts["compact"] = True
        elif arg == "--preview":
            opts["preview"] = True
        elif arg == "--preview-themes":
            opts["preview_themes"] = True
        elif arg == "--preview-styles":
            opts["preview_styles"] = True
        elif arg == "--list-themes":
            opts["list_themes"] = True
        elif arg == "--list-styles":
            opts["list_styles"] = True
        elif arg == "--list-widgets":
            opts["list_widgets"] = True
        i += 1
    return opts


def main() -> None:
    opts = parse_args(sys.argv[1:])

    if opts["list_themes"]:
        sys.stdout.write("\n".join(list(THEMES.keys()) + ["auto"]) + "\n")
        return

    if opts["list_styles"]:
        sys.stdout.write("\n".join(STYLES) + "\n")
        return

    if opts["list_widgets"]:
        sys.stdout.write("\n".join(sorted(ALL_WIDGETS)) + "\n")
        return

    render_kwargs = {
        "show": opts["show"],
        "hide": opts["hide"],
        "warn_tokens": opts["warn_tokens"],
    }

    if opts["preview_styles"]:
        theme = opts["theme"]
        for style in STYLES:
            sys.stdout.write(f"\033[1m[style: {style}]\033[0m\n")
            sys.stdout.write(
                render(SAMPLE_PAYLOAD, theme_name=theme, style_name=style, **render_kwargs)  # type: ignore[arg-type]
            )
            sys.stdout.write("\n")
        return

    if opts["preview_themes"]:
        style = opts["style"]
        compact = bool(opts["compact"])
        for name in THEMES:
            sys.stdout.write(f"\033[1m[theme: {name}]\033[0m\n")
            sys.stdout.write(
                render(SAMPLE_PAYLOAD, theme_name=name, style_name=style, compact=compact, **render_kwargs)  # type: ignore[arg-type]
            )
            sys.stdout.write("\n")
        return

    if opts["preview"]:
        sys.stdout.write(
            render(
                SAMPLE_PAYLOAD,
                theme_name=opts["theme"],  # type: ignore[arg-type]
                style_name=opts["style"],  # type: ignore[arg-type]
                compact=bool(opts["compact"]),
                **render_kwargs,  # type: ignore[arg-type]
            )
        )
        return

    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        return

    sys.stdout.write(
        render(
            data,
            theme_name=opts["theme"],  # type: ignore[arg-type]
            style_name=opts["style"],  # type: ignore[arg-type]
            compact=bool(opts["compact"]),
            **render_kwargs,  # type: ignore[arg-type]
        )
    )


if __name__ == "__main__":
    main()
