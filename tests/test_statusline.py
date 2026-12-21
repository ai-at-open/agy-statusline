"""Unit tests for agy-statusline (zero external dependencies)."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import statusline  # noqa: E402


class StatuslineRenderTests(unittest.TestCase):
    def test_all_styles_render_sample_payload(self) -> None:
        for style in statusline.STYLES:
            with self.subTest(style=style):
                out = statusline.render(statusline.SAMPLE_PAYLOAD, style_name=style)
                plain = statusline.ANSI_RE.sub("", out)
                self.assertTrue(out.endswith("\n"))
                self.assertIn("Gemini 4 Neon", plain)
                self.assertIn("18%", plain)

    def test_all_themes_render_with_default_style(self) -> None:
        for theme in list(statusline.THEMES.keys()) + ["auto"]:
            with self.subTest(theme=theme):
                out = statusline.render(statusline.SAMPLE_PAYLOAD, theme_name=theme)
                plain = statusline.ANSI_RE.sub("", out)
                self.assertIn("Context", plain)
                self.assertIn("Quota", plain)

    def test_compact_style_is_single_line(self) -> None:
        out = statusline.render(statusline.SAMPLE_PAYLOAD, style_name="compact")
        lines = [line for line in out.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)

    def test_default_vertical_padding_and_no_pad(self) -> None:
        padded = statusline.render(statusline.SAMPLE_PAYLOAD, style_name="tree")
        self.assertTrue(padded.startswith("\n"))
        self.assertTrue(padded.endswith("\n\n"))

        unpadded = statusline.render(
            statusline.SAMPLE_PAYLOAD, style_name="tree", pad=False
        )
        self.assertFalse(unpadded.startswith("\n"))
        self.assertFalse(unpadded.endswith("\n\n"))

    def test_context_row_owns_cache_and_warn_badges(self) -> None:
        out = statusline.render(
            statusline.SAMPLE_PAYLOAD, style_name="tree", warn_tokens="150k", pad=False
        )
        lines = [statusline.ANSI_RE.sub("", l) for l in out.splitlines() if l.strip()]
        self.assertEqual(len(lines), 3)
        # Line 1: header (identity + workspace), no cache/warn clutter
        self.assertIn("agy-statusline (main)", lines[0])
        self.assertNotIn("cache", lines[0])
        self.assertNotIn("⚠ >150K", lines[0])
        # Line 2: context owns cache hit rate and token warning badge
        self.assertIn("Context", lines[1])
        self.assertIn("⚠ >150K", lines[1])
        self.assertIn("cache 25%", lines[1])

    def test_narrow_terminal_width(self) -> None:
        narrow = dict(statusline.SAMPLE_PAYLOAD)
        narrow["terminal_width"] = 60
        for style in statusline.STYLES:
            with self.subTest(style=style):
                out = statusline.render(narrow, style_name=style)
                self.assertTrue(out.strip())

    def test_empty_payload_graceful(self) -> None:
        for style in statusline.STYLES:
            with self.subTest(style=style):
                out = statusline.render({}, style_name=style)
                plain = statusline.ANSI_RE.sub("", out)
                self.assertIn("No model", plain)

    def test_high_usage_and_low_quota_thresholds(self) -> None:
        payload = {
            "model": {"display_name": "Gemini 4 Pro", "id": "gemini-4-pro"},
            "context_window": {"context_window_size": 1_000_000, "used_percentage": 92.4},
            "quota": {
                "gemini-5h": {"remaining_fraction": 0.12, "reset_in_seconds": 900},
            },
            "terminal_width": 100,
        }
        out = statusline.render(payload, theme_name="tokyo-night", style_name="tree")
        self.assertIn(statusline.THEMES["tokyo-night"]["red"], out)
        plain = statusline.ANSI_RE.sub("", out)
        self.assertIn("92%", plain)
        self.assertIn("12%", plain)

    def test_quota_family_filtering(self) -> None:
        payload = {
            "model": {"display_name": "Gemini 4 Neon", "id": "gemini-4-neon"},
            "quota": {
                "gemini-5h": {"remaining_fraction": 0.80, "reset_in_seconds": 3600},
                "claude-5h": {"remaining_fraction": 0.40, "reset_in_seconds": 3600},
            },
        }
        buckets = dict(statusline.filter_quota_buckets(payload))
        self.assertIn("gemini-5h", buckets)
        self.assertNotIn("claude-5h", buckets)

    def test_parse_token_threshold_formats(self) -> None:
        self.assertEqual(statusline.parse_token_threshold("200k"), 200_000)
        self.assertEqual(statusline.parse_token_threshold("150K"), 150_000)
        self.assertEqual(statusline.parse_token_threshold("1.5m"), 1_500_000)
        self.assertEqual(statusline.parse_token_threshold("250000"), 250_000)
        self.assertEqual(statusline.parse_token_threshold("0"), 0)
        self.assertEqual(statusline.parse_token_threshold("off"), 0)
        self.assertEqual(statusline.parse_token_threshold("invalid"), statusline.DEFAULT_WARN_TOKENS)

    def test_custom_warn_tokens_badge(self) -> None:
        out_hit = statusline.render(statusline.SAMPLE_PAYLOAD, warn_tokens="150k")
        self.assertIn("⚠ >150K", statusline.ANSI_RE.sub("", out_hit))

        out_miss = statusline.render(statusline.SAMPLE_PAYLOAD, warn_tokens="500k")
        self.assertNotIn("⚠ >", statusline.ANSI_RE.sub("", out_miss))

        out_off = statusline.render(statusline.SAMPLE_PAYLOAD, warn_tokens="off")
        self.assertNotIn("⚠ >", statusline.ANSI_RE.sub("", out_off))

        payload_flag = {
            "model": {"display_name": "Gemini 4 Pro"},
            "exceeds_200k_tokens": True,
            "terminal_width": 100,
        }
        self.assertIn("⚠ >200K", statusline.ANSI_RE.sub("", statusline.render(payload_flag)))

    def test_live_current_usage_overrides_inflated_used_percentage(self) -> None:
        """Antigravity CLI's used_percentage can be scaled to auto-compaction ceiling
        or cumulative totals; statusline must derive live tokens and % from current_usage."""
        payload = {
            "model": {"display_name": "Gemini 4 Neon (High)"},
            "context_window": {
                "context_window_size": 1_048_576,
                "used_percentage": 12.0,
                "current_usage": {
                    "input_tokens": 4_315,
                    "output_tokens": 4_345,
                    "cache_creation_input_tokens": 0,
                    "cache_read_input_tokens": 53_216,
                },
            },
            "terminal_width": 110,
        }
        used_tokens, size, used_pct = statusline.compute_context_metrics(payload)
        self.assertEqual(used_tokens, 57_531.0)
        self.assertEqual(size, 1_048_576)
        self.assertAlmostEqual(used_pct, (57_531 / 1_048_576) * 100.0, places=3)

        for style in statusline.STYLES:
            with self.subTest(style=style):
                plain = statusline.ANSI_RE.sub(
                    "", statusline.render(payload, style_name=style, warn_tokens="100k")
                )
                self.assertIn("57.5K", plain)
                self.assertIn("5.5%", plain)
                self.assertNotIn("126K", plain)
                self.assertNotIn("⚠ >100K", plain)

    def test_current_usage_includes_cache_creation_tokens(self) -> None:
        payload = {
            "model": {"display_name": "Gemini 4 Neon"},
            "context_window": {
                "context_window_size": 1_000_000,
                "used_percentage": 40.0,
                "current_usage": {
                    "input_tokens": 10_000,
                    "cache_read_input_tokens": 20_000,
                    "cache_creation_input_tokens": 5_000,
                },
            },
        }
        used_tokens, _, used_pct = statusline.compute_context_metrics(payload)
        self.assertEqual(used_tokens, 35_000.0)
        self.assertAlmostEqual(used_pct, 3.5, places=3)

    def test_fallback_to_used_percentage_when_current_usage_absent_or_zero(self) -> None:
        payload_empty_usage = {
            "model": {"display_name": "Gemini 4 Neon"},
            "context_window": {
                "context_window_size": 1_000_000,
                "used_percentage": 25.0,
                "current_usage": {
                    "input_tokens": 0,
                    "cache_read_input_tokens": 0,
                    "cache_creation_input_tokens": 0,
                },
            },
        }
        used_tokens, _, used_pct = statusline.compute_context_metrics(payload_empty_usage)
        self.assertEqual(used_tokens, 250_000.0)
        self.assertEqual(used_pct, 25.0)

    def test_cache_hit_rate_and_hide(self) -> None:
        plain = statusline.ANSI_RE.sub("", statusline.render(statusline.SAMPLE_PAYLOAD))
        self.assertIn("cache 25%", plain)

        hidden = statusline.ANSI_RE.sub(
            "", statusline.render(statusline.SAMPLE_PAYLOAD, hide="cache")
        )
        self.assertNotIn("cache ", hidden)

    def test_project_and_git_branch(self) -> None:
        plain = statusline.ANSI_RE.sub("", statusline.render(statusline.SAMPLE_PAYLOAD))
        self.assertIn("agy-statusline (main)", plain)

        hidden = statusline.ANSI_RE.sub(
            "", statusline.render(statusline.SAMPLE_PAYLOAD, hide="git")
        )
        self.assertNotIn("agy-statusline", hidden)

        # Direct .git/HEAD read on this repo (no subprocess)
        branch = statusline.read_git_branch(str(ROOT))
        self.assertTrue(branch is not None and len(branch) > 0)

    def test_extra_official_fields_and_remaining_amount(self) -> None:
        payload = {
            "model": {"display_name": "Gemini 4 Neon"},
            "agent": {"name": "reviewer"},
            "artifact_count": 3,
            "conversation_title": "Refactor statusline widgets cleanly",
            "quota": {
                "gemini-credits": {"remaining_amount": 42, "reset_in_seconds": 3600},
            },
            "terminal_width": 110,
        }
        for style in statusline.STYLES:
            with self.subTest(style=style):
                plain = statusline.ANSI_RE.sub(
                    "", statusline.render(payload, style_name=style, show="title")
                )
                self.assertIn("42", plain)
                if style != "compact":
                    self.assertIn("@reviewer", plain.lower())
                    self.assertIn("3 artifacts", plain.lower())
                    self.assertIn("refactor statusline", plain.lower())


class StatuslineCLITests(unittest.TestCase):
    def _run(self, *args: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / "statusline.py"), *args],
            input=stdin,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_list_styles(self) -> None:
        res = self._run("--list-styles")
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip().splitlines(), list(statusline.STYLES))

    def test_list_themes(self) -> None:
        res = self._run("--list-themes")
        self.assertEqual(res.returncode, 0)
        expected = list(statusline.THEMES.keys()) + ["auto"]
        self.assertEqual(res.stdout.strip().splitlines(), expected)

    def test_list_widgets(self) -> None:
        res = self._run("--list-widgets")
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.strip().splitlines(), sorted(statusline.ALL_WIDGETS))

    def test_preview_flags_succeed(self) -> None:
        for flag in ("--preview", "--preview-styles", "--preview-themes"):
            with self.subTest(flag=flag):
                res = self._run(flag)
                self.assertEqual(res.returncode, 0)
                self.assertTrue(res.stdout.strip())

    def test_stdin_json_and_malformed_json(self) -> None:
        ok = self._run(stdin=json.dumps(statusline.SAMPLE_PAYLOAD))
        self.assertEqual(ok.returncode, 0)
        self.assertIn("Gemini 4 Neon", statusline.ANSI_RE.sub("", ok.stdout))

        bad = self._run(stdin="{not valid json")
        self.assertEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, "")


if __name__ == "__main__":
    unittest.main()
