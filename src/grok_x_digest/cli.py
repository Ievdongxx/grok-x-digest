"""CLI that asks the local Grok Build agent for a read-only X digest."""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

_HEADINGS: dict[str, dict[str, str]] = {
    "zh": {
        "name": "Chinese (zh)",
        "tldr": "一句话结论",
        "views": "核心观点",
        "posts": "代表性帖子",
        "sentiment": "情绪与争议点",
        "empty": "未找到相关讨论",
    },
    "en": {
        "name": "English (en)",
        "tldr": "TL;DR",
        "views": "Key viewpoints",
        "posts": "Representative posts",
        "sentiment": "Sentiment and points of controversy",
        "empty": "No results",
    },
}

_ATTRIBUTION = "Generated with grok-x-digest via Grok Build x_search"


def build_prompt(topic: str, lang: str, days: int) -> str:
    """Prompt the agent to search X read-only and return a fixed Markdown digest."""
    headings = _HEADINGS[lang]
    return f"""You are a read-only research agent. Use ONLY the x_search tool.

Search X discussion of the following topic from the last {days} days:
{topic}

Rules:
- Use only the x_search tool. Do not use any other tool.
- This session is read-only. Forbidden actions: posting, replying, liking, reposting, following.
- Do not run shell commands. Do not download anything.
- Write every heading and the digest body in {headings["name"]}.
- Return ONLY a Markdown digest. No preamble, no commentary before the first heading.
- Never invent posts, accounts, dates, quotes, or URLs. Every post must come from x_search.
- If nothing relevant is found, say so honestly under the first heading: "{headings["empty"]}". Do not fabricate a digest.

Use this exact structure:

# {headings["tldr"]}
One line only.

# {headings["views"]}
3 to 5 key viewpoints as a bullet list.

# {headings["posts"]}
Representative posts. For each post include: account, date, short summary, and a direct https://x.com/ URL.

# {headings["sentiment"]}
Overall sentiment and the points of controversy.
"""


def run_grok(prompt: str, grok_bin: str) -> str:
    """Run the local Grok Build CLI and return its stdout."""
    command = [
        grok_bin,
        "--no-subagents",
        "--max-turns",
        "6",
        "--reasoning-effort",
        "low",
        "--tools",
        "x_search",
        "--deny",
        "MCPTool",
        "-p",
        prompt,
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Grok binary not found: {grok_bin}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Grok timed out after 600 seconds") from exc
    except OSError as exc:
        raise RuntimeError(f"Failed to run Grok binary {grok_bin!r}: {exc}") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        message = f"Grok exited with status {result.returncode}"
        if detail:
            message = f"{message}: {detail}"
        raise RuntimeError(message)
    return result.stdout


def clean_output(text: str) -> str:
    """Drop agent chatter that appears before the first Markdown heading."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("#"):
            return "\n".join(lines[index:]).rstrip()
    return text.rstrip()


def _heading_entries(text: str) -> tuple[list[str], list[int], list[str]]:
    """Return lines, indexes of `# ` headings, and the stripped heading titles."""
    lines = text.splitlines()
    indexes = [index for index, line in enumerate(lines) if line.startswith("# ")]
    titles = [lines[index][2:].strip() for index in indexes]
    return lines, indexes, titles


def _section_body(lines: list[str], indexes: list[int], heading_offset: int) -> str:
    """Body between one heading and the next heading, or the end of the text."""
    start = indexes[heading_offset] + 1
    end = indexes[heading_offset + 1] if heading_offset + 1 < len(indexes) else len(lines)
    return "\n".join(lines[start:end])


def _ordered_heading_offsets(titles: list[str], expected: tuple[str, ...]) -> list[int] | None:
    """Offsets of expected headings in order, or None when any heading is missing."""
    matched: list[int] = []
    position = 0
    for index, title in enumerate(titles):
        if position < len(expected) and title == expected[position]:
            matched.append(index)
            position += 1
    if position != len(expected):
        return None
    return matched


def validate_digest(text: str, lang: str) -> None:
    """Require four ordered sections with a source link, or an exact empty notice.

    The only empty-result accept is a TLDR first heading whose section body
    strips to exactly the language empty marker. Every other digest must contain
    the four headings in order, a https://x.com/ URL inside the posts section,
    and at least five non-empty body lines.
    """
    headings = _HEADINGS[lang]
    expected = (
        headings["tldr"],
        headings["views"],
        headings["posts"],
        headings["sentiment"],
    )
    lines, indexes, titles = _heading_entries(text)

    if indexes and titles[0] == headings["tldr"]:
        if _section_body(lines, indexes, 0).strip() == headings["empty"]:
            return

    if headings["tldr"] not in titles:
        raise RuntimeError("grok output did not contain the expected digest structure")

    matched = _ordered_heading_offsets(titles, expected)
    if matched is None:
        if "https://x.com/" not in text:
            raise RuntimeError("grok output contained no source links")
        raise RuntimeError("grok output did not contain the expected digest structure")

    posts_body = _section_body(lines, indexes, matched[2])
    if "https://x.com/" not in posts_body:
        raise RuntimeError("grok output contained no source links")

    body_lines = sum(1 for line in lines if not line.startswith("# ") and line.strip())
    if body_lines < 5:
        raise RuntimeError("grok output did not contain the expected digest structure")


def render_header(topic: str, generated_on: date | None = None) -> str:
    """Small attribution block placed above the digest body."""
    when = (generated_on or date.today()).isoformat()
    return f"Topic: {topic}\nDate: {when}\n{_ATTRIBUTION}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grok-x-digest",
        description="Turn a topic into a structured digest of X discussion.",
    )
    parser.add_argument("topic", help="Topic to search on X")
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        default="zh",
        help="Digest language (default: zh)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="How many days of discussion to cover (default: 30)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="Write the digest to this file instead of stdout",
    )
    parser.add_argument(
        "--grok-bin",
        default="grok",
        help="Grok Build CLI executable (default: grok)",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Parse arguments, run Grok, and print or save the digest."""
    args = build_parser().parse_args(argv)
    if args.days < 1:
        raise SystemExit("error: --days must be a positive integer")

    prompt = build_prompt(args.topic, args.lang, args.days)
    try:
        raw = run_grok(prompt, args.grok_bin)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    body = clean_output(raw)
    try:
        validate_digest(body, args.lang)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    document = f"{render_header(args.topic)}\n\n{body}\n"
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass

    if args.out is None:
        try:
            sys.stdout.write(document)
        except (OSError, UnicodeEncodeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        return

    try:
        args.out.write_text(document, encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
