# grok-x-digest

> Built with Grok Build: the code was written and end-to-end tested through the Grok Build CLI, working from a spec by an orchestrator, then independently reviewed by Codex. More in [How this was built](#how-this-was-built--%E8%BF%99%E4%B8%AA%E9%A1%B9%E7%9B%AE%E6%98%AF%E6%80%8E%E4%B9%88%E9%80%A0%E5%87%BA%E6%9D%A5%E7%9A%84).
>
> 用 Grok Build 造的。任务书出自调度员，代码和端到端测试是靠 Grok Build CLI 做出来的，最后让 Codex 独立审了一遍。怎么造的，看下面「这个项目是怎么造出来的」。

Give it a topic, get back a structured digest of what people on X are actually saying. Grok Build's `x_search` does the searching.

给它一个话题，它调用 Grok Build CLI 的 `x_search` 去 X（Twitter）上搜真实的讨论，整理成一份带原帖链接的结构化 Markdown 摘要，一眼就能看完。

## Why I built this / 为什么做这个

I research topics on X almost every day for my creator work. When a new AI tool drops, I'd rather hear from people who've actually tried it than read the launch post. I used to scroll search results and kept losing the good posts, until I noticed I was asking Grok to run the same search by hand every day and just reading its summary. This tool is that habit, saved as a command. Its first real job was researching the Grok for Builders program itself; the digest is in `examples/`.

我差不多天天要上 X 查东西：新出了个 AI 工具，值不值得用、价格有没有坑、真用过的人怎么说。以前都是自己刷搜索结果，好帖子刷过去就再也找不到了。后来发现，我其实每天都在手动叫 Grok 替我搜、替我总结，干脆存成一条命令。它接的第一个正式活儿，是调研 Grok for Builders 这个计划本身，成品在 `examples/` 里躺着。

## Requirements / 环境要求

- [Grok Build CLI](https://x.ai), installed and logged in (`grok models` should list models)
- Python 3.10+

## Usage / 用法

Install the package first, from a clone of this repo:

```
pip install -e .
```

```
# Basic: digest a topic (defaults to the last 30 days of discussion)
python -m grok_x_digest "Muse Power subscription"

# Chinese output, save to a file
python -m grok_x_digest "东京自由行 攻略" --lang zh --out digest.md

# English output
python -m grok_x_digest "Grok for Builders" --lang en --out builders.md
```

## Output / 输出示例

一份摘要分四块：一句话结论、核心观点（3–5 条）、代表性帖子（带链接）、情绪与争议点。

Real digests made with this tool are in [`examples/`](https://github.com/Ievdongxx/grok-x-digest/blob/master/examples). Below is an excerpt from an actual run (topic: "Grok for Builders"), unedited:

> # TL;DR
>
> xAI's Grok for Builders opened applications around 4 Dec 2026, and discussion is a rush to apply for free Ultra plus early access, mixed with doubts about duration, who qualifies, and how well Grok Build actually codes.
>
> # Representative posts
>
> - **eric zakariasson (@ericzakariasson)** — Fri, 04 Dec 2026 — Launch: Grok for Builders for builders, developers, and open-source maintainers; tokens, early access, and a direct line to the team. https://x.com/ericzakariasson/status/2128904992685973913
> - **void🪐 (@NsikakX)** — Sat, 05 Dec 2026 — After three days with Grok Build: gets jobs done but struggles on complex work, poor debugging, hallucinated fixes. https://x.com/NsikakX/status/2129186471252812259

## How it works / 原理

The tool builds a constrained prompt for the Grok Build CLI: use only `x_search`, stay read-only, return the digest in a fixed structure. No API key of your own is needed; it runs on your existing Grok login.

不调用付费 API，直接复用你已经登录的 Grok Build CLI，结果存成一个 Markdown 文件。

## Limitations / 局限

- It needs the Grok Build CLI installed and logged in on your machine. No hosted version, no API-key mode.
- A digest is only as good as what `x_search` finds. Quiet topics give thin digests, and the tool says so rather than inventing posts to fill the page.
- It organises what people said and doesn't fact-check any of it. In a summary, a confident post and a correct post look the same.
- It's a personal project, built around one person's workflow. Not affiliated with xAI or X.

得在本机装好并登录 Grok Build CLI 才能用，没有托管版，也没有 API key 模式。摘要的质量取决于 `x_search` 能搜到什么，冷门话题只会有薄薄一份，它会如实写“没找到”，不会编帖子来凑数。它整理的是大家怎么说，不负责核实对错：说得自信和说得对，在摘要里长得一样。还有，这是个人项目，按一个人的工作流做的，和 xAI、X 没有关联。

## How this was built / 这个项目是怎么造出来的

The repo is itself a product of the workflow it runs on. An orchestrator wrote a file-by-file spec, Grok Build wrote the code from it, and the orchestrator verified the result: re-ran the tests, generated the digests in `examples/` end to end. Codex's independent read-only review then failed the first version (the read-only constraint was prompt-only, and malformed output was accepted). Two fix rounds later, with a tool allowlist, an explicit MCP denial, structural output validation and a test suite grown from 4 to 24, the re-review passed with notes. The full trace, failed first dispatch included, is in the sibling repo ai-workbench-kit, in `examples/grok-x-digest-case.md`. No API fees were spent at any step: every agent ran on existing subscriptions, directed from a phone.

这个仓库本身，就是靠它所依赖的那套工作流造出来的：调度员写任务书，Grok Build 写代码，调度员验货，Codex 终审。Codex 第一轮给了 Fail（只读约束只靠提示词，残缺的输出也会被当成摘要），修了两轮才 pass-with-notes，测试从 4 个加到 24 个。完整留痕在姊妹仓库 ai-workbench-kit 的 `examples/grok-x-digest-case.md` 里，连第一次派工失败也写在里面。全程零 API 费用，靠的都是已有订阅，人在手机上指挥。

## The workbench model / 背后的工作台模式

This project came out of a small multi-model workflow I now use for most of my projects: me commanding from a phone, an orchestrator writing specs, Grok Build building, Codex reviewing. It's written up as a reusable kit in the sibling repo ai-workbench-kit, with this project's full trace as the case study. The seats are different vendors' models, so they don't share blind spots; everything runs on subscriptions I already have, so there are no API bills; and nothing public (publishing, submitting, paying) happens without my explicit go-ahead. It's not a world first, and the kit's README says so plainly.

这个项目是我现在做大多数项目的那套固定班子造的：人在手机上指挥，调度员写任务书，Grok Build 施工，Codex 审查。整套流程连同本项目的完整留痕，整理在姊妹仓库 ai-workbench-kit 里。席位用的是不同厂商的模型，盲区不会重合。全程用的都是已有订阅，也就没有 API 账单。凡是对外的动作，发布、提交、付款，都得等我点头。这不是首创，kit 的 README 里写得很清楚。

## License

MIT
