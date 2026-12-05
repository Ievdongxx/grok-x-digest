# grok-x-digest

> **Built with Grok Build** — this project was specced, implemented, and end-to-end tested through the Grok Build CLI, then independently reviewed by Codex. See [How this was built](#how-this-was-built--这个项目是怎么造出来的).
>
> **由 Grok Build 建造** — 本项目的任务书、代码实现与端到端测试都经 Grok Build CLI 完成，再由 Codex 独立审查。见下方「这个项目是怎么造出来的」。

**Turn any topic into a structured digest of what people are actually saying on X — powered by Grok Build's `x_search`.**

给一个话题，grok-x-digest 会调用 Grok Build CLI 的 `x_search` 工具搜索 X（Twitter）上的真实讨论，并整理成一份带原文链接的结构化 Markdown 摘要：核心观点、代表性帖子、情绪倾向，一眼看完。

## Why I built this / 为什么做这个

I research topics on X almost every day for my creator work — a new AI tool drops, and I want to know what people who actually tried it think, not what the launch post says. I used to scroll search results and lose the good posts. Then I noticed I was asking Grok to run the same search for me by hand, every day, and just reading its summary. This tool is that habit, saved as a command. Its first real job was researching the Grok for Builders program itself — that digest is in `examples/`.

我每天都要在 X 上查东西：新出的 AI 工具值不值得用、价格有没有坑、真实用户怎么说。以前是自己刷搜索结果，刷过的好帖子回头就找不到。后来发现我其实天天在手动让 Grok 帮我搜、帮我总结，干脆把这个动作存成了一条命令。它的第一份正式工作，就是调研 Grok for Builders 这个计划本身 — 成品在 `examples/` 里躺着。

## Requirements / 环境要求

- [Grok Build CLI](https://x.ai) installed and logged in (`grok models` should list models)
- Python 3.10+

## Usage / 用法

Install the package first (from a clone of this repo) / 先安装本包：

```bash
pip install -e .
```

```bash
# Basic: digest a topic (defaults to the last 30 days of discussion)
python -m grok_x_digest "Muse Power subscription"

# Chinese output, save to a file
python -m grok_x_digest "东京自由行 攻略" --lang zh --out digest.md

# English output
python -m grok_x_digest "Grok for Builders" --lang en --out builders.md
```

## Output / 输出示例

See [`examples/`](examples/) for real digests generated with this tool. An excerpt from an actual run (topic: "Grok for Builders", unedited):

摘要包含四部分：**一句话结论**、**核心观点**（3–5 条）、**代表性帖子**（含链接）、**情绪与争议点**。下面是真实运行输出的节选（话题：Grok for Builders，未编辑）：

> # TL;DR
> xAI's Grok for Builders opened applications around 4 Dec 2026, and discussion is a rush to apply for free Ultra plus early access, mixed with doubts about duration, who qualifies, and how well Grok Build actually codes.
>
> # Representative posts
> - **eric zakariasson (@ericzakariasson)** — Fri, 04 Dec 2026 — Launch: Grok for Builders for builders, developers, and open-source maintainers; tokens, early access, and a direct line to the team. https://x.com/ericzakariasson/status/2128904992685973913
> - **void🪐 (@NsikakX)** — Sat, 05 Dec 2026 — After three days with Grok Build: gets jobs done but struggles on complex work, poor debugging, hallucinated fixes. https://x.com/NsikakX/status/2129186471252812259

## How it works / 原理

The CLI builds a constrained prompt for the Grok Build CLI: use only the `x_search` tool, read-only, and return the digest in a fixed structure. No API key of your own is needed — it runs on your existing Grok login.

本工具不调用付费 API，而是复用你已登录的 Grok Build CLI：构造一个受约束的提示词（只用 `x_search`、只读、固定输出结构），再把结果落成 Markdown 文件。

## Limitations / 局限

- It needs the Grok Build CLI installed and logged in on your machine. There is no hosted version and no API-key mode.
- The digest is only as good as what `x_search` finds. Quiet topics produce thin digests; the tool says so instead of inventing posts to fill the page.
- It organises what people said. It does not fact-check them — a confident post and a correct post look the same in a summary.
- Personal project, built for one person's workflow. Not affiliated with xAI or X.

- 必须在本机装好并登录 Grok Build CLI，没有托管版，也没有 API key 模式。
- 摘要质量取决于 `x_search` 能搜到什么。冷门话题就只有薄薄一份，它会如实写"没找到"，不会编帖子凑数。
- 它整理的是"大家怎么说"，不负责核实对错 — 说得自信和说得对，在摘要里长得一样。
- 个人项目，按一个人的工作流做的，与 xAI 和 X 无关。

## How this was built / 这个项目是怎么造出来的

This repo is itself a product of the workflow it runs on: an orchestrator wrote a file-by-file spec, **Grok Build wrote the code** from that spec, and the orchestrator verified it (re-ran the tests, generated the digests in `examples/` end to end). An independent read-only review by **Codex** then failed the first version (the read-only constraint was prompt-only, and malformed output was accepted); two fix rounds later — a tool allowlist plus an explicit MCP denial, structural output validation, and a test suite grown from 4 to 24 — the re-review passed with notes. The full trace, including a failed first dispatch, is in the sibling repo ai-workbench-kit's `examples/grok-x-digest-case.md`. No API fees were spent at any step — every agent ran on existing subscriptions, directed from a phone.

这个仓库本身就是它所依赖的工作流的产物：调度员写逐文件任务书，**Grok Build 按任务书写代码**，调度员亲自验货（复跑测试、端到端生成 `examples/` 里的摘要）；**Codex 独立只读终审第一轮给了 Fail**（只读约束只靠提示词、残缺输出会被当成摘要），经两轮修复——工具白名单 + 显式拒绝 MCP、输出结构校验、测试从 4 个扩到 24 个——复审 pass-with-notes。全程零 API 费用——所有 agent 都跑在已有订阅上，由手机指挥。完整留痕（包括第一次派工失败）见姊妹仓库 ai-workbench-kit 的 `examples/grok-x-digest-case.md`。

## The workbench model / 背后的工作台模式

This project was produced by a small multi-model workflow — a human commanding from a phone, an orchestrator writing specs, Grok Build building, Codex reviewing — that I now use for most of my projects. It is written up as a reusable kit in the sibling repo **ai-workbench-kit**, with this project's full trace as the case study. The short version of what makes it different: the seats are different vendors' models, so they don't share blind spots; everything runs on subscriptions I already have, so there are no API bills; and anything public — publishing, submitting, paying — waits for my explicit go-ahead. It is not a world first, and the kit's README says so plainly.

这个项目是我现在做大多数项目的固定班子造的：人在手机上指挥，调度员写任务书，Grok Build 施工，Codex 审查。整套流程（含本项目的完整留痕）整理在姊妹仓库 **ai-workbench-kit**。差异一句话：席位是不同厂商的模型，盲区不重合；全程跑已有订阅，零 API 账单；所有对外动作都等我本人点头。不是首创，kit 的 README 里写得很清楚。

## License

MIT
