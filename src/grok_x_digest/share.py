"""Turn a finished digest into a shareable HTML page and an X thread draft."""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

from grok_x_digest.cli import _ATTRIBUTION, _HEADINGS

_LIMIT = 280
_URL_WEIGHT = 23
_PREFIX_RESERVE = 10

_URL_RE = re.compile(r"https?://\S+")
_CJK_RE = re.compile(
    "[\u1100-\u11ff\u2e80-\u9fff\ua000-\ua4ff\uac00-\ud7ff"
    "\uf900-\ufaff\ufe30-\ufe4f\uff00-\uff60\uffe0-\uffe6]"
)

_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？.!?])\s*")


def weighted_len(text: str) -> int:
    """X-style weighted character count: URLs 23, CJK/fullwidth 2, else 1."""
    total = 0
    position = 0
    for match in _URL_RE.finditer(text):
        total += sum(2 if _CJK_RE.match(char) else 1 for char in text[position : match.start()])
        total += _URL_WEIGHT
        position = match.end()
    total += sum(2 if _CJK_RE.match(char) else 1 for char in text[position:])
    return total


def _detect_lang(titles: list[str]) -> str | None:
    for lang, headings in _HEADINGS.items():
        if headings["tldr"] in titles:
            return lang
    return None


def parse_digest(text: str) -> dict:
    """Split a digest document into header fields and its four sections."""
    lines = text.splitlines()
    indexes = [index for index, line in enumerate(lines) if line.startswith("# ")]
    titles = [lines[index][2:].strip() for index in indexes]
    lang = _detect_lang(titles)
    if lang is None:
        raise ValueError("digest is missing the 'tldr' section")
    headings = _HEADINGS[lang]

    topic = ""
    date_str = ""
    for line in lines[: indexes[0] if indexes else len(lines)]:
        if line.startswith("Topic: "):
            topic = line[len("Topic: ") :].strip()
        elif line.startswith("Date: "):
            date_str = line[len("Date: ") :].strip()

    sections: dict[str, str] = {}
    for key in ("tldr", "views", "posts", "sentiment"):
        title = headings[key]
        if title not in titles:
            raise ValueError(f"digest is missing the '{key}' section")
        offset = titles.index(title)
        start = indexes[offset] + 1
        end = indexes[offset + 1] if offset + 1 < len(indexes) else len(lines)
        sections[key] = "\n".join(lines[start:end]).strip()

    def bullets(body: str) -> list[str]:
        items = []
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith("- ") or stripped.startswith("* "):
                items.append(stripped[2:].strip())
            elif stripped and items:
                items[-1] = f"{items[-1]} {stripped}"
        return items

    return {
        "topic": topic,
        "date": date_str,
        "lang": lang,
        "tldr": sections["tldr"],
        "views": bullets(sections["views"]),
        "posts": bullets(sections["posts"]),
        "sentiment": sections["sentiment"],
    }


def _hard_split(text: str, budget: int) -> list[str]:
    """Split text so every piece fits the weighted budget."""
    pieces: list[str] = []
    current = ""
    for char in text:
        if current and weighted_len(current + char) > budget:
            pieces.append(current)
            current = char
        else:
            current += char
    if current:
        pieces.append(current)
    return pieces


def _split_unit(text: str, budget: int) -> list[str]:
    """Split one thread unit at sentence boundaries first, then hard-split."""
    if weighted_len(text) <= budget:
        return [text]
    sentences = [part for part in _SENTENCE_SPLIT_RE.split(text) if part]
    pieces: list[str] = []
    current = ""
    for sentence in sentences:
        if weighted_len(sentence) > budget:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(_hard_split(sentence, budget))
        elif current and weighted_len(current + sentence) > budget:
            pieces.append(current)
            current = sentence
        else:
            current += sentence
    if current:
        pieces.append(current)
    return pieces


def build_thread(digest: dict, lang: str) -> list[str]:
    """Assemble the thread posts, each within the 280 weighted limit."""
    topic = digest["topic"]
    if lang == "zh":
        hook = f"🧵 {topic}｜X 上大家怎么说？"
        sentiment_prefix = "情绪面："
    else:
        hook = f"🧵 {topic} — what X is saying"
        sentiment_prefix = "Sentiment: "

    units = [f"{hook}\n{digest['tldr']}"]
    units.extend(digest["views"])
    units.extend(digest["posts"])
    sentiment = digest["sentiment"].replace("\n", " ")
    with_prefix = sentiment_prefix + sentiment
    if weighted_len(with_prefix) <= _LIMIT - _PREFIX_RESERVE:
        units.append(with_prefix)
    else:
        units.append(sentiment)

    budget = _LIMIT - _PREFIX_RESERVE
    pieces: list[str] = []
    for unit in units:
        pieces.extend(_split_unit(unit, budget))

    if len(pieces) == 1:
        return pieces
    total = len(pieces)
    return [f"({index}/{total}) {piece}" for index, piece in enumerate(pieces, start=1)]


def render_thread_md(digest: dict, lang: str) -> str:
    """Markdown draft of the thread with per-post weighted counts."""
    posts = build_thread(digest, lang)
    total = len(posts)
    lines = [
        f"# X 帖子串草稿：{digest['topic']}",
        f"生成日期：{digest['date']}｜共 {total} 条",
        "",
    ]
    for index, post in enumerate(posts, start=1):
        lines.append(f"--- {index}/{total}（加权字数 {weighted_len(post)}/280）---")
        lines.append(post)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _inline(text: str) -> str:
    """Escape text, then restore **bold** and linkify bare URLs."""
    escaped = html.escape(text)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    return _URL_RE.sub(r'<a href="\g<0>">\g<0></a>', escaped)


_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{topic} · grok-x-digest</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ margin: 0; font-family: -apple-system, "PingFang SC", "Microsoft YaHei", system-ui, sans-serif; background: #f6f7f9; color: #1c2333; }}
  @media (prefers-color-scheme: dark) {{ body {{ background: #14171d; color: #e8ebf1; }} .card {{ background: #1e232e !important; }} .meta {{ color: #9aa4b5 !important; }} }}
  .wrap {{ max-width: 720px; margin: 0 auto; padding: 28px 16px 48px; }}
  h1 {{ font-size: 24px; margin: 0 0 6px; }}
  .meta {{ color: #68707e; font-size: 13px; margin-bottom: 20px; }}
  .card {{ background: #fff; border-radius: 12px; padding: 18px 20px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(16,24,40,.06); }}
  .tldr {{ border-left: 4px solid #e8590c; font-size: 17px; line-height: 1.6; }}
  h2 {{ font-size: 16px; margin: 4px 0 10px; }}
  ul {{ margin: 0; padding-left: 20px; line-height: 1.7; }}
  p {{ line-height: 1.7; margin: 0 0 10px; }}
  a {{ color: #1d6fd1; word-break: break-all; }}
  footer {{ text-align: center; color: #68707e; font-size: 12px; margin-top: 28px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{topic}</h1>
  <div class="meta">{date} · {attribution}</div>
  <div class="card tldr">{tldr}</div>
  <div class="card"><h2>{views_heading}</h2><ul>{views}</ul></div>
  <div class="card"><h2>{posts_heading}</h2><ul>{posts}</ul></div>
  <div class="card"><h2>{sentiment_heading}</h2>{sentiment}</div>
  <footer>Generated with grok-x-digest via Grok Build x_search</footer>
</div>
</body>
</html>
"""


def render_html(digest: dict, lang: str) -> str:
    """Standalone HTML share page for one digest."""
    headings = _HEADINGS[lang]
    views = "".join(f"<li>{_inline(item)}</li>" for item in digest["views"])
    posts = "".join(f"<li>{_inline(item)}</li>" for item in digest["posts"])
    sentiment = "".join(
        f"<p>{_inline(paragraph)}</p>"
        for paragraph in digest["sentiment"].split("\n\n")
        if paragraph.strip()
    )
    return _PAGE_TEMPLATE.format(
        lang=lang,
        topic=html.escape(digest["topic"]),
        date=html.escape(digest["date"]),
        attribution=html.escape(_ATTRIBUTION),
        tldr=_inline(digest["tldr"]),
        views_heading=html.escape(headings["views"]),
        views=views,
        posts_heading=html.escape(headings["posts"]),
        posts=posts,
        sentiment_heading=html.escape(headings["sentiment"]),
        sentiment=sentiment,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grok-x-digest-share",
        description="Turn a digest file into an HTML share page and an X thread draft.",
    )
    parser.add_argument("digest", type=Path, help="Digest Markdown file to convert")
    parser.add_argument(
        "--out-dir",
        type=Path,
        help="Where to write the outputs (default: same directory as the digest)",
    )
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        help="Thread language (default: detected from the digest)",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Parse arguments, read the digest, and write the two share artifacts."""
    args = build_parser().parse_args(argv)
    try:
        text = args.digest.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    try:
        digest = parse_digest(text)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    lang = args.lang or digest["lang"]
    out_dir = args.out_dir or args.digest.parent
    html_path = out_dir / f"{args.digest.stem}-share.html"
    thread_path = out_dir / f"{args.digest.stem}-thread.md"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        html_path.write_text(render_html(digest, lang), encoding="utf-8")
        thread_path.write_text(render_thread_md(digest, lang), encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(html_path)
    print(thread_path)


if __name__ == "__main__":
    main()
