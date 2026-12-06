#!/usr/bin/env python3
"""Custom Antigravity CLI (agy) status line: clean Context Window + Quota UI."""

from __future__ import annotations

import json
import sys

# Tokyo Night-friendly ANSI 256-color palette
RESET = "\033[0m"
BOLD = "\033[1m"

FG_TEXT = "\033[38;5;253m"
FG_SUB = "\033[38;5;247m"
FG_LABEL = "\033[38;5;243m"
FG_MUTED = "\033[38;5;239m"

FG_CYAN = "\033[38;5;117m"
FG_BLUE = "\033[38;5;111m"
FG_PURPLE = "\033[38;5;141m"
FG_GREEN = "\033[38;5;114m"
FG_YELLOW = "\033[38;5;221m"
FG_ORANGE = "\033[38;5;215m"
FG_RED = "\033[38;5;203m"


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


def usage_color(used_pct: float) -> str:
    if used_pct >= 85:
        return FG_RED
    if used_pct >= 65:
        return FG_YELLOW
    return FG_CYAN


def quota_color(left_pct: float) -> str:
    if left_pct <= 15:
        return FG_RED
    if left_pct <= 35:
        return FG_YELLOW
    return FG_GREEN


def render_bar(used_pct: float, width: int = 20) -> str:
    clamped = max(0.0, min(100.0, used_pct))
    filled = int(round(width * clamped / 100.0))
    empty = max(0, width - filled)
    color = usage_color(clamped)
    return f"{color}{'━' * filled}{FG_MUTED}{'─' * empty}{RESET}"


def render_header(data: dict, width: int) -> str:
    state = (data.get("agent_state") or "idle").lower()
    state_map = {
        "idle": (FG_GREEN, "●"),
        "working": (FG_CYAN, "◉"),
        "tool_use": (FG_BLUE, "⚙"),
        "reviewing": (FG_YELLOW, "◈"),
        "error": (FG_RED, "✖"),
        "initializing": (FG_SUB, "◌"),
        "authenticating": (FG_YELLOW, "◌"),
    }
    st_color, st_icon = state_map.get(state, (FG_SUB, "●"))

    model = data.get("model") or {}
    model_name = model.get("display_name") or model.get("id") or "No model"

    parts = [f"{st_color}{st_icon}{RESET} {BOLD}{FG_TEXT}{model_name}{RESET}"]

    cycle_mode = data.get("cycle_mode")
    if cycle_mode:
        mode_color = FG_PURPLE if cycle_mode == "plan" else FG_BLUE
        parts.append(f"{mode_color}{cycle_mode}{RESET}")

    sandbox = data.get("sandbox") or {}
    if sandbox.get("enabled"):
        parts.append(f"{FG_GREEN}sandbox{RESET}")

    subagents = data.get("subagents") or []
    running_subs = sum(1 for s in subagents if s.get("status") == "running")
    if running_subs:
        parts.append(f"{FG_CYAN}{running_subs} subagent{'s' if running_subs > 1 else ''}{RESET}")

    task_count = data.get("task_count") or 0
    if task_count:
        parts.append(f"{FG_YELLOW}{task_count} task{'s' if task_count > 1 else ''}{RESET}")

    pending = data.get("pending_input_count") or 0
    if pending:
        parts.append(f"{FG_ORANGE}{pending} queued{RESET}")

    if data.get("tool_confirmation_pending"):
        parts.append(f"{FG_YELLOW}confirm{RESET}")

    vim = data.get("vim") or {}
    if vim.get("mode"):
        parts.append(f"{FG_PURPLE}VIM:{vim['mode']}{RESET}")

    cost = data.get("cost") or {}
    total_usd = cost.get("total_usd")
    if isinstance(total_usd, (int, float)) and total_usd > 0 and width >= 75:
        parts.append(f"{FG_SUB}${total_usd:.2f}{RESET}")

    sep = f"  {FG_MUTED}·{RESET}  "
    return sep.join(parts)


def render_context(data: dict, width: int) -> str:
    cw = data.get("context_window") or {}
    size = cw.get("context_window_size") or 0
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_pct = 0.0

    bar_w = 22 if width >= 90 else (16 if width >= 70 else 10)
    bar = render_bar(used_pct, bar_w)
    pct_color = usage_color(used_pct)
    pct_text = f"{used_pct:.0f}%" if (used_pct >= 10 or used_pct == 0) else f"{used_pct:.1f}%"
    pct_str = f"{pct_color}{BOLD}{pct_text}{RESET}"

    if size > 0:
        used_tokens = size * (used_pct / 100.0)
        free_tokens = max(0.0, size - used_tokens)
        if width >= 80:
            detail = (
                f"{FG_TEXT}{fmt_tokens(used_tokens)}{RESET}"
                f"{FG_LABEL} / {fmt_tokens(size)}{RESET}"
                f"  {FG_MUTED}({FG_LABEL}Free {fmt_tokens(free_tokens)}{FG_MUTED}){RESET}"
            )
        else:
            detail = f"{FG_SUB}{fmt_tokens(used_tokens)}/{fmt_tokens(size)}{RESET}"
    else:
        total = (cw.get("total_input_tokens") or 0) + (cw.get("total_output_tokens") or 0)
        detail = f"{FG_SUB}{fmt_tokens(total)} tok{RESET}" if total > 0 else f"{FG_LABEL}ready{RESET}"

    label = f"{FG_LABEL}Context{RESET}" if width >= 70 else f"{FG_LABEL}Ctx{RESET}"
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


def render_quota(data: dict, width: int) -> str | None:
    quota = data.get("quota")
    if not isinstance(quota, dict) or not quota:
        return None

    model = data.get("model") or {}
    model_name = (model.get("display_name") or model.get("id") or "").lower()
    active_is_3p = any(k in model_name for k in ("claude", "gpt", "o1", "o3", "o4"))

    # Show only the active model family's quota (hides noisy 3p buckets on Gemini)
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
            col = quota_color(left_pct)
            ring = quota_ring(frac)
            reset_part = f" {FG_LABEL}({reset_s}){RESET}" if reset_s and width >= 75 else ""
            items.append(
                f"{FG_SUB}{name}{RESET} {col}{BOLD}{left_pct:.0f}%{RESET} {col}{ring}{RESET}{reset_part}"
            )
        elif amount is not None:
            reset_part = f" {FG_LABEL}({reset_s}){RESET}" if reset_s and width >= 75 else ""
            items.append(f"{FG_SUB}{name}{RESET} {FG_GREEN}{BOLD}{amount}{RESET}{reset_part}")

    if not items:
        return None

    label = f"{FG_LABEL}Quota  {RESET}" if width >= 70 else f"{FG_LABEL}Qta{RESET}"
    sep = f"  {FG_MUTED}·{RESET}  "
    return f"{label}  {sep.join(items)}"


def main() -> None:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except Exception:
        return

    width = data.get("terminal_width") or 100
    header_line = render_header(data, width)
    context_line = render_context(data, width)
    quota_line = render_quota(data, width)

    if quota_line:
        lines = [
            header_line,
            f"{FG_MUTED}├{RESET} {context_line}",
            f"{FG_MUTED}╰{RESET} {quota_line}",
        ]
    else:
        lines = [
            header_line,
            f"{FG_MUTED}╰{RESET} {context_line}",
        ]

    sys.stdout.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
