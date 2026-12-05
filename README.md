# grok-x-digest

> **Built with Grok Build** — this project was specced, implemented, and end-to-end tested through the Grok Build CLI, then independently reviewed by Codex. See [How this was built](#how-this-was-built--这个项目是怎么造出来的).
>
> **由 Grok Build 建造** — 本项目的任务书、代码实现与端到端测试都经 Grok Build CLI 完成，再由 Codex 独立审查。见下方「这个项目是怎么造出来的」。

**Turn any topic into a structured digest of what people are actually saying on X — powered by Grok Build's `x_search`.**

给一个话题，grok-x-digest 会调用 Grok Build CLI 的 `x_search` 工具搜索 X（Twitter）上的真实讨论，并整理成一份带原文链接的结构化 Markdown 摘要：核心观点、代表性帖子、情绪倾向，一眼看完。

## Why / 为什么做这个

Content research on X usually means doom-scrolling search results. This tool compresses that into one command: ask a question, get a sourced digest you can quote, share, or build on.

做内容研究时，在 X 上搜话题往往要刷半天。这个工具把流程压缩成一条命令：输入话题，拿到一份有出处、可引用的摘要。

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

See [`examples/`](examples/) for real digests generated with this tool.

摘要包含四部分：**一句话结论**、**核心观点**（3–5 条）、**代表性帖子**（含链接）、**情绪与争议点**。

## How it works / 原理

The CLI builds a constrained prompt for the Grok Build CLI: use only the `x_search` tool, read-only, and return the digest in a fixed structure. No API key of your own is needed — it runs on your existing Grok login.

本工具不调用付费 API，而是复用你已登录的 Grok Build CLI：构造一个受约束的提示词（只用 `x_search`、只读、固定输出结构），再把结果落成 Markdown 文件。

## How this was built / 这个项目是怎么造出来的

This repo is itself a product of the workflow it runs on: an orchestrator wrote a file-by-file spec, **Grok Build wrote the code** from that spec, and the orchestrator verified it (re-ran the tests, generated the digests in `examples/` end to end). An independent read-only review by **Codex** then failed the first version (the read-only constraint was prompt-only, and malformed output was accepted); two fix rounds later — a tool allowlist plus an explicit MCP denial, structural output validation, and a test suite grown from 4 to 24 — the re-review passed with notes. The full trace, including a failed first dispatch, is in the sibling repo ai-workbench-kit's `examples/grok-x-digest-case.md`. No API fees were spent at any step — every agent ran on existing subscriptions, directed from a phone.

这个仓库本身就是它所依赖的工作流的产物：调度员写逐文件任务书，**Grok Build 按任务书写代码**，调度员亲自验货（复跑测试、端到端生成 `examples/` 里的摘要）；**Codex 独立只读终审第一轮给了 Fail**（只读约束只靠提示词、残缺输出会被当成摘要），经两轮修复——工具白名单 + 显式拒绝 MCP、输出结构校验、测试从 4 个扩到 24 个——复审 pass-with-notes。全程零 API 费用——所有 agent 都跑在已有订阅上，由手机指挥。完整留痕（包括第一次派工失败）见姊妹仓库 ai-workbench-kit 的 `examples/grok-x-digest-case.md`。

## The workbench model / 背后的工作台模式

This repo is one work product of a **Supervisor–Worker workbench**: a human commander gives orders in plain language; an orchestrator turns them into written, verifiable task specs; worker agents from *different vendors* execute; a different vendor's model cross-reviews; the orchestrator verifies before anything is delivered. The kit form of this workflow — charter template, spec template, review checklist, dispatch scripts, and this project's full trace as a case study — lives in the sibling repo **ai-workbench-kit**.

What is actually different about running work this way:

- **Genuinely heterogeneous review** — the seats are three different vendors' models (e.g. Grok builds, Codex reviews), not one model wearing three role prompts, so blind spots are not shared.
- **Zero API fees** — every seat runs on subscriptions the commander already has, driven through their CLIs. No metered API key is required at any step.
- **A human gate by design** — publishing, submitting, paying, and account actions always wait for the commander's explicit approval; no agent can decide them alone.
- **Auditable trace** — spec, raw output, and review verdict are filed per task, so a delivery can be checked after the fact instead of trusted.

Honest positioning: none of this is a world first. LangGraph, CrewAI, and AutoGen are mature multi-agent frameworks, and CLI orchestrators such as awslabs/cli-agent-orchestrator, topology-loop, and mco are more engineered than this workflow. The difference is the seat it is built for — one person, often commanding from a phone, running research, writing, and everyday business through the same pattern, with a playbook in Chinese — not a claim of technical superiority.

本仓库是 **Supervisor–Worker（调度员—执行席位）工作台** 的一个产物：指挥官用自然语言下令，调度员把命令写成可验收的任务书，不同厂商的 agent 分工执行，再由另一家模型交叉复核，调度员验货后才交付。这套流程的工具包形态（章程模板、任务书模板、审查清单、派工脚本，以及本项目的完整留痕案例）在姊妹仓库 **ai-workbench-kit**。它的真实差异点：三家异构模型互审而非同一模型换提示词；全程复用已开订阅、零 API 费；发布/提交/付款等外发动作永远有人工闸门；每个任务留痕可审计。同时诚实说明：这不是首创——LangGraph、CrewAI、AutoGen 是成熟框架，awslabs/cli-agent-orchestrator、topology-loop、mco 等 CLI 编排项目工程上更成熟；本模式的差异在场景（个人创作者、手机指挥、非代码任务、中文 playbook），不在技术优越性。

## License

MIT
