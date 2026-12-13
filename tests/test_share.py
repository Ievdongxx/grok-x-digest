"""Unit tests for the share-page / thread-draft generator. Never calls grok."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from grok_x_digest.share import (  # noqa: E402
    build_thread,
    parse_digest,
    render_html,
    render_thread_md,
    weighted_len,
)

_ZH_SAMPLE = """Topic: 测试话题
Date: 2026-12-13
Generated with grok-x-digest via Grok Build x_search

# 一句话结论
这是结论。

# 核心观点
- 观点一
- 观点二

# 代表性帖子
- **账号（@abc）**，2026-12-13。内容摘要。https://x.com/abc/status/123

# 情绪与争议点
整体平和。
"""


class WeightedLenTests(unittest.TestCase):
    def test_ascii_counts_one_each(self) -> None:
        self.assertEqual(weighted_len("hello"), 5)

    def test_cjk_counts_two_each(self) -> None:
        self.assertEqual(weighted_len("你好世界"), 8)

    def test_url_counts_23(self) -> None:
        self.assertEqual(weighted_len("看 https://x.com/a/status/1 好"), 29)

    def test_mixed_text(self) -> None:
        self.assertEqual(weighted_len("ab 中文 cd"), 10)


class ParseDigestTests(unittest.TestCase):
    def test_zh_sample_fields(self) -> None:
        digest = parse_digest(_ZH_SAMPLE)
        self.assertEqual(digest["topic"], "测试话题")
        self.assertEqual(digest["date"], "2026-12-13")
        self.assertEqual(digest["lang"], "zh")
        self.assertEqual(digest["tldr"], "这是结论。")
        self.assertEqual(digest["views"], ["观点一", "观点二"])
        self.assertEqual(len(digest["posts"]), 1)
        self.assertIn("https://x.com/abc/status/123", digest["posts"][0])
        self.assertEqual(digest["sentiment"], "整体平和。")

    def test_missing_section_raises(self) -> None:
        broken = _ZH_SAMPLE.replace("# 情绪与争议点\n整体平和。", "")
        with self.assertRaises(ValueError):
            parse_digest(broken)


class BuildThreadTests(unittest.TestCase):
    def test_first_post_has_hook_and_tldr(self) -> None:
        posts = build_thread(parse_digest(_ZH_SAMPLE), "zh")
        self.assertIn("🧵", posts[0])
        self.assertIn("测试话题", posts[0])
        self.assertIn("这是结论。", posts[0])

    def test_all_posts_within_limit(self) -> None:
        posts = build_thread(parse_digest(_ZH_SAMPLE), "zh")
        for post in posts:
            self.assertLessEqual(weighted_len(post), 280)

    def test_long_viewpoint_is_split(self) -> None:
        long_view = "这是一个很长的观点。" * 40  # 440 weighted chars
        sample = _ZH_SAMPLE.replace("- 观点一", f"- {long_view}")
        posts = build_thread(parse_digest(sample), "zh")
        self.assertGreater(len(posts), 3)
        for post in posts:
            self.assertLessEqual(weighted_len(post), 280)


class RenderTests(unittest.TestCase):
    def test_html_contains_topic_and_escapes_script(self) -> None:
        sample = _ZH_SAMPLE.replace("这是结论。", "结论 <script>alert(1)</script>")
        page = render_html(parse_digest(sample), "zh")
        self.assertIn("测试话题", page)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_html_linkifies_post_url(self) -> None:
        page = render_html(parse_digest(_ZH_SAMPLE), "zh")
        self.assertIn('<a href="https://x.com/abc/status/123">', page)

    def test_thread_md_has_counts(self) -> None:
        draft = render_thread_md(parse_digest(_ZH_SAMPLE), "zh")
        self.assertIn("加权字数", draft)
        self.assertIn("/280", draft)
        self.assertIn("共", draft)


if __name__ == "__main__":
    unittest.main()
