"""Unit tests for the digest CLI. Never calls grok."""

from __future__ import annotations

import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from grok_x_digest.cli import (  # noqa: E402
    build_prompt,
    clean_output,
    main,
    run_grok,
    validate_digest,
)

_FORBIDDEN = ("posting", "replying", "liking", "reposting", "following")


class BuildPromptTests(unittest.TestCase):
    def test_english_prompt_contains_topic_forbiddens_and_language(self) -> None:
        prompt = build_prompt("Muse Power subscription", "en", 30)
        self.assertIn("Muse Power subscription", prompt)
        self.assertIn("30", prompt)
        lowered = prompt.lower()
        for word in _FORBIDDEN:
            self.assertIn(word, lowered)
        self.assertIn("shell", lowered)
        self.assertIn("download", lowered)
        self.assertIn("x_search", prompt)
        self.assertIn("English (en)", prompt)

    def test_chinese_prompt_names_the_language(self) -> None:
        prompt = build_prompt("东京自由行", "zh", 7)
        self.assertIn("东京自由行", prompt)
        self.assertIn("Chinese (zh)", prompt)
        self.assertIn("一句话结论", prompt)
        lowered = prompt.lower()
        for word in _FORBIDDEN:
            self.assertIn(word, lowered)


class CleanOutputTests(unittest.TestCase):
    def test_strips_preamble_before_first_heading_and_keeps_body(self) -> None:
        text = (
            "Sure — I searched X and here is the digest.\n"
            "No tools besides search were used.\n"
            "\n"
            "# 一句话结论\n"
            "人们在讨论价格。\n"
            "\n"
            "# 核心观点\n"
            "- 观点一\n"
            "   \n"
        )
        cleaned = clean_output(text)
        self.assertTrue(cleaned.startswith("# 一句话结论"))
        self.assertIn("# 核心观点", cleaned)
        self.assertIn("- 观点一", cleaned)
        self.assertNotIn("Sure", cleaned)
        self.assertNotIn("No tools", cleaned)
        self.assertFalse(cleaned.endswith(" "))
        self.assertFalse(cleaned.endswith("\n"))

    def test_keeps_text_that_already_starts_with_a_heading(self) -> None:
        text = "# TL;DR\nOne line.\n"
        self.assertEqual(clean_output(text), "# TL;DR\nOne line.")


class RunGrokTests(unittest.TestCase):
    def test_missing_binary_raises_runtime_error(self) -> None:
        with self.assertRaises(RuntimeError):
            run_grok("prompt", "/nonexistent/grok-xyz")

    def test_nonzero_exit_raises_runtime_error(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=1,
            stdout="",
            stderr="search failed",
        )
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
            with self.assertRaises(RuntimeError):
                run_grok("prompt", "grok")

    def test_success_command_limits_tools_to_x_search(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="digest",
            stderr="",
        )
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed) as run:
            self.assertEqual(run_grok("prompt", "grok"), "digest")
        command = run.call_args.args[0]
        self.assertIn("--tools", command)
        self.assertIn("x_search", command)
        self.assertIn("--deny", command)
        self.assertIn("MCPTool", command)
        deny_at = command.index("--deny")
        self.assertEqual(command[deny_at + 1], "MCPTool")
        self.assertEqual(run.call_args.kwargs["encoding"], "utf-8")
        self.assertEqual(run.call_args.kwargs["errors"], "replace")

    def test_success_command_denies_mcp_tools(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="digest",
            stderr="",
        )
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed) as run:
            run_grok("prompt", "grok")
        command = run.call_args.args[0]
        self.assertIn("--deny", command)
        self.assertIn("MCPTool", command)
        deny_at = command.index("--deny")
        self.assertEqual(command[deny_at + 1], "MCPTool")


_VALID_ZH = (
    "# 一句话结论\n"
    "人们在讨论价格。\n"
    "\n"
    "# 核心观点\n"
    "- 价格偏高。\n"
    "- 有人觉得值。\n"
    "\n"
    "# 代表性帖子\n"
    "- 某人讨论价格。https://x.com/someone/status/1\n"
    "\n"
    "# 情绪与争议点\n"
    "整体中性，价格是争议点。\n"
)

_VALID_EN = (
    "# TL;DR\n"
    "One line summary.\n"
    "\n"
    "# Key viewpoints\n"
    "- First viewpoint.\n"
    "- Second viewpoint.\n"
    "\n"
    "# Representative posts\n"
    "- @acct (2026-12-01): A note. https://x.com/acct/status/1\n"
    "\n"
    "# Sentiment and points of controversy\n"
    "Overall mixed.\n"
)


class ValidateDigestTests(unittest.TestCase):
    def test_valid_zh_digest_passes(self) -> None:
        validate_digest(_VALID_ZH, "zh")

    def test_complete_four_section_digest_passes(self) -> None:
        validate_digest(_VALID_EN, "en")
        validate_digest(_VALID_ZH, "zh")

    def test_empty_marker_passes_without_links(self) -> None:
        validate_digest("# 一句话结论\n未找到相关讨论\n", "zh")
        validate_digest("# TL;DR\nNo results\n", "en")

    def test_exact_empty_marker_passes(self) -> None:
        validate_digest("# TL;DR\n\nNo results\n\n", "en")
        validate_digest("# 一句话结论\n  未找到相关讨论  \n", "zh")

    def test_missing_heading_raises(self) -> None:
        text = "人们在讨论价格。\nhttps://x.com/someone/status/1\n"
        with self.assertRaises(RuntimeError) as caught:
            validate_digest(text, "zh")
        self.assertEqual(
            str(caught.exception),
            "grok output did not contain the expected digest structure",
        )

    def test_missing_link_raises(self) -> None:
        text = "# 一句话结论\n人们在讨论价格。\n"
        with self.assertRaises(RuntimeError) as caught:
            validate_digest(text, "zh")
        self.assertEqual(
            str(caught.exception),
            "grok output contained no source links",
        )

    def test_codex_counterexamples_raise(self) -> None:
        cases = (
            "# TL;DR\nhttps://x.com/",
            "# TL;DR\nNo results were withheld.",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(RuntimeError):
                    validate_digest(text, "en")

    def test_extra_word_after_empty_marker_raises(self) -> None:
        with self.assertRaises(RuntimeError):
            validate_digest("# TL;DR\nNo results today\n", "en")
        with self.assertRaises(RuntimeError):
            validate_digest("# TL;DR\nNo results\ntoday\n", "en")

    def test_link_outside_posts_section_raises(self) -> None:
        text = (
            "# TL;DR\n"
            "See https://x.com/someone/status/1 for context.\n"
            "\n"
            "# Key viewpoints\n"
            "- First viewpoint.\n"
            "- Second viewpoint.\n"
            "\n"
            "# Representative posts\n"
            "- Someone summarized the thread without a url.\n"
            "\n"
            "# Sentiment and points of controversy\n"
            "Overall mixed.\n"
        )
        with self.assertRaises(RuntimeError) as caught:
            validate_digest(text, "en")
        self.assertEqual(
            str(caught.exception),
            "grok output contained no source links",
        )

    def test_fewer_than_five_body_lines_raises(self) -> None:
        text = (
            "# TL;DR\n"
            "One line summary.\n"
            "\n"
            "# Key viewpoints\n"
            "- First viewpoint.\n"
            "\n"
            "# Representative posts\n"
            "- @acct (2026-12-01): A note. https://x.com/acct/status/1\n"
            "\n"
            "# Sentiment and points of controversy\n"
            "Overall mixed.\n"
        )
        with self.assertRaises(RuntimeError) as caught:
            validate_digest(text, "en")
        self.assertEqual(
            str(caught.exception),
            "grok output did not contain the expected digest structure",
        )


class MainTests(unittest.TestCase):
    def test_nonpositive_days_exits(self) -> None:
        with self.assertRaises(SystemExit):
            main(["topic", "--days", "0"])

    def test_malformed_digest_exits(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="not a digest",
            stderr="",
        )
        stderr = io.StringIO()
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
            with patch("grok_x_digest.cli.sys.stderr", stderr):
                with self.assertRaises(SystemExit) as caught:
                    main(["topic"])
        self.assertEqual(caught.exception.code, 1)
        self.assertIn(
            "grok output did not contain the expected digest structure",
            stderr.getvalue(),
        )
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_out_oserror_prints_error_and_exits(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="# 一句话结论\n未找到相关讨论\n",
            stderr="",
        )
        stderr = io.StringIO()
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
            with patch("grok_x_digest.cli.sys.stderr", stderr):
                with patch.object(Path, "write_text", side_effect=OSError("permission denied")):
                    with self.assertRaises(SystemExit) as caught:
                        main(["topic", "--out", "digest.md"])
        self.assertEqual(caught.exception.code, 1)
        message = stderr.getvalue()
        self.assertIn("error:", message)
        self.assertIn("permission denied", message)
        self.assertNotIn("Traceback", message)

    def test_stdout_write_survives_reconfigure_failure(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="# 一句话结论\n未找到相关讨论\n",
            stderr="",
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
            with patch("grok_x_digest.cli.sys.stdout", stdout):
                with patch("grok_x_digest.cli.sys.stderr", stderr):
                    main(["topic"])
        self.assertIn("未找到相关讨论", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_ascii_stdout_is_reconfigured_before_write(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="# 一句话结论\n未找到相关讨论\n",
            stderr="",
        )
        buffer = io.BytesIO()
        stdout = io.TextIOWrapper(buffer, encoding="ascii", errors="strict")
        stderr = io.StringIO()
        with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
            with patch("grok_x_digest.cli.sys.stdout", stdout):
                with patch("grok_x_digest.cli.sys.stderr", stderr):
                    main(["topic"])
                    stdout.flush()
        written = buffer.getvalue().decode("utf-8")
        self.assertIn("未找到相关讨论", written)
        self.assertEqual(stderr.getvalue(), "")

    def test_stdout_write_failure_prints_error_and_exits(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["grok"],
            returncode=0,
            stdout="# 一句话结论\n未找到相关讨论\n",
            stderr="",
        )
        failures = (
            OSError("broken pipe"),
            UnicodeEncodeError("ascii", "文", 0, 1, "ordinal not in range"),
        )
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                stdout = io.StringIO()

                def reconfigure(*args: object, **kwargs: object) -> None:
                    raise ValueError("cannot reconfigure")

                def write(text: str, error: BaseException = failure) -> int:
                    raise error

                stdout.reconfigure = reconfigure  # type: ignore[method-assign]
                stdout.write = write  # type: ignore[method-assign]
                stderr = io.StringIO()
                with patch("grok_x_digest.cli.subprocess.run", return_value=completed):
                    with patch("grok_x_digest.cli.sys.stdout", stdout):
                        with patch("grok_x_digest.cli.sys.stderr", stderr):
                            with self.assertRaises(SystemExit) as caught:
                                main(["topic"])
                self.assertEqual(caught.exception.code, 1)
                message = stderr.getvalue()
                self.assertIn("error:", message)
                self.assertNotIn("Traceback", message)


if __name__ == "__main__":
    unittest.main()
