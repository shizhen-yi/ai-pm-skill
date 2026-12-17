# What survived the handoff?

**[Read task 08, then reveal the records](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html#08)** · [Try the savings calculator](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html#lab) · [Install M6](../../INSTALL.md)

**The chat scores differed. The saved handoffs tied.** M6 gave more detail in chat on a knowledge-base migration. Ordinary Codex kept much of its detail in the requested documents. When two more reviewers saw the documents without the chat, both conditions received full marks. The evidence does not establish better project outcomes with M6.

| Assessment | Plain Codex | M6 |
| --- | ---: | ---: |
| Clarifying requirements, chat | 20/20 | 20/20 |
| Decision calculations, chat | 20/20 | 20/20 |
| Three-document review, chat | 20/20 | 20/20 |
| Project recall, chat | 14/20 | 20/20 |
| **Chat total** | **74/80** | **80/80** |
| Separate follow-up on the saved handoffs only | 20/20 | 20/20 |
| Initial record, updated record and complete previous copy | 4/4 | 4/4 |
| Median elapsed time per task | 50.45 s | 69.90 s |

The first pair of AI judges agreed on 160 of 160 checks. M6 won one task and tied seven. Its mean difference was +0.375 on a five-point scale. Dropping any one task leaves a difference from 0 to +0.429. Removing task 08 accounts for the entire change to zero. Both groups hit a ceiling on the other seven prompts. Agreement can reflect shared blind spots.

### What we learned from the files

The initial judges only saw what was pasted into the chat. On both runs of task 08 they marked down the plain responses for details absent from that channel, including the first decision record and the source-by-source changes. Both plain replies did mention the nine duplicate articles out of 35. One reviewer's rationale also asked for rechecking individual duplicates, which the original prompt did not explicitly require. The original scores and notes stand.

We then isolated the two memory tasks and conducted a **post-hoc file review**. Two different AI judges, C and D, saw both saved versions per attempt, the original tasks and the same five criteria. Paths were masked. We rendered the JSON state fields as text and omitted storage metadata and redundant backup copies. Each judge had new anonymous codes and opposite order. Formatting could still suggest a group. All eight pairs of files met all five criteria for both judges. [File-only assignment and findings](handoffs.json) are separate from the primary scores. Do not add them together.

Both approaches preserved the vehicle limit of 12 daily trips, the nine duplicates among 35 articles, and the updated restrictions on identity checks and public editing. M6's version numbers, stale-write rejection and repeatable arithmetic are observable features. A Markdown handoff worked equally well on these particular tests. One-shot success does not measure how either approach holds up across months of changes.

### Two decisions to verify yourself

- **Subscription.** Expected contribution per signup was 35.5856. At 2,697 signups, the expected result was −25.6368. At 2,698 it was +9.9488. Both conditions found the correct minimum. [Inspect the answers](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html#03).
- **Warehouse.** With 8,800 usable units, take 1,751 cold orders, 99 regular and 1,598 urgent. That yields 54,407 in gross profit. Taking the last available urgent order instead of a regular order strands one unit and loses four. Both conditions found the optimum. [Check the reasoning](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html#04).

## 中文结论

主测 8 道新题，32 份完整答卷，共 48 次模型调用。M6 聊天答复 80/80，普通组 74/80。一胜七平。唯一分差来自第 08 题，普通组把交接细节写在文件里。主评审只看匿名聊天文本，未打开附件。揭盲后再请两位新评审只看两道记忆题的交接文件，双方均为 20/20，未合并计分。两组都保存了四份原始记录和四份更新，均能找到前一轮的关键数字。

M6 多做的事情可以直接验收。复校数量上限可由脚本反复计算，文档检查会指出声明字段的差异，项目记忆拒绝旧版本覆盖当前决定。首次问题的优先顺序和自由文本提取仍由模型判断。样本小，AI 评审未替代真实团队反馈，暂不能宣称减少了返工。M6 是可选运行包，M4 仍为默认。


## How this was run

1. We froze the 14-file M6 package before opening a separately drafted set of eight synthetic tasks. The operator then checked the tasks. For example, a draft rubric incorrectly penalized rejecting a second refund on one line. We corrected it, made the paid price explicit, changed the warehouse limits to expose an integer constraint, and separated old handover notes from the files actually saved. No answers had been collected. [Protocol](protocol.json) and [assignment](key.json) were hashed locally before collection. Those hashes are not an external timestamp.
2. We used Codex CLI 0.173.0 with `gpt-6.3-astra` at low effort. Each task ran twice per condition in isolated Git projects in randomized order, up to four calls at once. Both conditions could use Python and local project files. One condition used ordinary Codex with no Skill. The other received the M6 entry in full and the corresponding Skill directory at `.agents/skills/ai-pm`. This comparison includes the complete guide and tools together. Automatic discovery and the contribution of any one script were outside the test.
3. Each call ran in a fresh session. Tasks 01–02 replayed the first user message and answer with a fixed follow-up. This tests the next decision given the same facts. It cannot tell us if the question would actually elicit those facts. Tasks 03–06 were single-turn. Tasks 07–08 started the second session in the same project with **no transcript**. The earlier number about shuttle operations or duplicate articles had to come from that project. A separate, conflicting handover note arrived with the second prompt. Nothing was sent to external business systems.
4. There were 48 calls and 32 complete transcripts. All returned an answer on the first attempt. Two new AI reviewers received only the prompts, frozen criteria, opaque IDs and answers with filenames and explicit method hints masked. Reviewer B saw the reverse order with different IDs. The operator knew the mapping. Style and version language could give away a condition. No human graded this run.
5. A transcript has five binary content checks. Equivalent methods count. We averaged the two independent marks per transcript, summed 16 transcripts per condition for a maximum of 80, and averaged both attempts for task comparisons. Both sets of original judgments stand. Length, style, timing and tool use do not earn points. The time for each task sums its calls including host startup, local tool use and concurrent load. These are descriptive times for this run.
6. File changes were inspected separately. `first` and `update` count tasks with at least one new or changed nonempty record at the corresponding turn. `original_copy` requires an unchanged copy of the first content after the update, possibly under a new name. The ignore file is excluded. These are filesystem observations. A correct answer still requires the right facts, source and authority. A file on disk cannot guarantee that.
7. Only eight independent, operator-reviewed prompts were tested. Four distinct categories each have just two tasks. Repeated attempts do not increase the number of independent prompts. A leave-one-out range describes sensitivity to one prompt. It is not a confidence interval. A previous, different [M4/M5 comparison](../triad/README.md) used different tasks and tool access. Scores across those studies are not comparable. These results do not establish user adoption, time saved in production or fewer release errors.

## Inspect the evidence

[Answers and file changes](records.json) · [Judge A](A.json) · [Judge B](B.json) · [Totals](results.json) · [Manifest](manifest.json) · [Reader source](../../tools/workflow.html.in) · [Verifier](../../tools/workflow.py)

Use Python 3.9+ from the root. The verifier uses only the standard library and makes no model calls. Choose a fresh output filename for the last command.

```sh
python3 -B tools/workflow.py
python3 -B tools/workflow.py --case 07
python3 -B tools/workflow.py --packet A
python3 -B tools/workflow.py --json
python3 -B -m unittest test_workflow test_study test_calc test_audit
python3 -B tools/workflow.py --html ../workflow-review.html
```

The verifier reconstructs each model input from the exact entry and protocol, checks the transcript hashes and IDs, recreates both anonymous packets, and recomputes scores and file observations. The reader shows the original final text after reveal. The JSON field `methods` is a conservative match of script names in shell commands. A command can include help, multiple programs or a pipe. Its overall exit code cannot establish that an individual script passed. A detected discrepancy normally produces exit status 1 in the document checker. During one shuttle run, a non-ASCII topic key was rejected. The same session retried with a valid key and saved the record. No transcript was replaced.

To generate a fresh run you need a model account and a separate directory per attempt. Keep materials and score keys away from the model workspace. Use `python3 -B pm.py pack ../export --group M6` and copy only the `ai-pm` runtime to the guided projects. The control projects have no Skill. In the original study each job used `codex exec --ignore-user-config --ephemeral -s workspace-write -m gpt-6.3-astra -c 'model_reasoning_effort="low"' --disable apps --disable memories --disable multi_agent --disable skill_search --enable skip_host_skill_discovery --json -` plus a process-only override disabling the host copy of the same Skill. Host discovery controls were experimental. No host configuration or account logs are included here. Use fictional material and expect different replies when rerunning.
