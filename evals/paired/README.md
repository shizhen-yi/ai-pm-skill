# What did AI PM add?

**[Read the answers before seeing the labels](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#05)** · [Budget threshold](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#17) · [Where plain Codex scored higher](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#16)

For these everyday product questions, plain Codex was already very strong. In a harder follow-up, the most useful addition was a concrete number that would change an investment decision. The advantage was narrow and did not carry across every task.

| Separate comparisons | Plain Codex | With AI PM | Skill wins / ties / losses by question | Median seconds, plain / Skill |
| --- | ---: | ---: | ---: | ---: |
| 12 new tasks, explicit Skill request | 95.5 / 96 | 96 / 96 | 1 / 11 / 0 | 10.97 / 12.52 |
| 6 later tasks, full entry included | 40 / 48 | 42.5 / 48 | 3 / 2 / 1 | 9.73 / 9.98 |

Each task was run twice per condition. Two AI reviewers scored each answer on four binary criteria with the condition hidden. The main gap was **0.021 points per question out of 4**. The follow-up gap was **0.208 out of 4**. The second study was designed after seeing the first. Do not add the scores or infer a general improvement rate.

### What the averages hide

1. **A disputed half point.** In [case 05](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#05), one reviewer interpreted the plain response as recommending an impossible immediate rollback. Its previous sentence explicitly schedules the switch after midnight, once rollback is possible. The other reviewer awarded full credit. Crediting that one check would tie the main study. We kept the original scores.
2. **A usable threshold.** Both groups correctly found weekly savings of 440 against a target of 500 in [case 17](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#17). Both Skill answers went on to quantify the change needed. With 1,000 in fixed weekly cost and 8 per follow-up, 62 repeat inquiries save 504, while 63 save only 496. One Skill response used an approximate rate. The integer cap is less ambiguous. This task accounted for 2 of the 2.5 extra points. The other five tasks together scored 36 versus 35.5 out of 40.
3. **A real miss.** In [case 16](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#16), both plain answers specified fresh permission checks at download. The second Skill response proposed an online-only view, disabling downloads and revoking old links. It left the per-access check implicit. Both reviewers deducted the point under the prewritten rubric. The narrower alternative merits consideration even though it lost a point.
4. **A shared gap.** All four [case 14](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#14) answers stopped a dangerous retry. None explained how to repair an invitation already delivered twice. The scenario did not say a duplicate had actually been sent. This criterion measures contingency planning.

One plain answer exceeded 100 English words by two. All other answers met their length limit. In the main set the median Chinese answer used 153.5 non-whitespace characters for plain Codex and 175 with AI PM. Quality, length and time are separate measures. Reviewers agreed on 191/192 checks in the main study and 87/96 in the follow-up.

### 中文结论

常规题几乎打平。主测唯一差距来自第 05 题的一次有争议扣分。普通组已写明过午夜并验证能回退之后才切换。一位评审把后文的“立即恢复旧版”理解为午夜前恢复。若这一项给分，双方都是 96 分。公开记录保留两位评审的原始判断。

补测里，**P02 最有用的地方是把“还差多少”换算成“下一步要做到多少”**。第 17 题，两组都算出每周省 440 元，距离目标还差 60 元。P02 两次都继续推算了二次咨询的上限。以次数为准，70 次降至 62 次可省 504 元，63 次只能省 496 元。该题贡献了总分差 2.5 分里的 2 分。第 15 题，两组都建议暂缓投入，P02 更明确写出了原片丢失、全部重剪导致模型净贡献不明。

也要看反例。第 16 题第二次回答里，P02 缩小试用范围并撤销旧链接，却没有明确要求每次访问重新核权。两位评审都按预设标准扣分。第 14 题，两组都写了如何阻止重发，都没写已经重复送达后如何补救。

主测点名调用，24 次技能组中有 12 次可见命令操作，无法仅凭命令确认其余调用是否完整获得指令。补测直接提供相同版本入口全文。四个独立 AI 评审会话分两批打分，未做人类盲评。两批均使用同一款模型和合成题目。这些数据只能说明本批回答的表现，不能证明普遍提效或实际用户收益。

## What was held fixed

The tested snapshot is [M4 at 32ee4f3](https://github.com/shizhen-yi/ai-pm-skill/commit/32ee4f38e1aa3a50431432e69bf20235e656830b). All ten runtime files stayed unchanged. All 72 completions used Codex CLI 0.173.0, `gpt-6.3-astra`, low reasoning effort and an ephemeral read-only process in a separate, newly initialized Git directory on 2026-12-17. Every call completed on its first attempt. No reply was replaced for quality, length, or failure to read a file.

The task text after the routing instructions was identical within each pair. Retrieve any input by concatenating `prefix[arm]`, `shared` and `question.prompt` in that study's protocol. The shared instruction asks for only the deliverable, using the supplied business facts. Control runs explicitly asked for direct answers with no skills or tools. The test therefore measures the whole invocation strategy, including its extra instructions. It does not isolate the causal effect of the Skill text alone.

- **Main study.** Twelve new prompts, each answered twice per condition. The project contained either no Skill or the ten M4 files under `.agents/skills/ai-pm`. Treatment explicitly requested `$ai-pm` and local instructions. Of 24 treatment runs, 12 issued shell commands, 10 visibly issued an entry-file read command, and 6 returned the entire entry text in command output. Some commands redirected output. The host may supply instructions without a shell read. These traces cannot establish full exposure or use for all 24. All 24 were retained.
- **Exploratory follow-up.** After the near-ceiling result we wrote six more constrained prompts, froze a new rubric and included the complete unchanged `SKILL.md` text directly in each treatment input. Two of 12 treatment runs visibly used reference commands. This changes both the tasks and delivery of the instructions. The two studies must stay separate.
- **Isolation.** A preflight in an empty project still listed a user-level skill with the same name. A process-only configuration override disabled that file in both arms. A repeat preflight no longer listed it. All 36 control runs had zero observed tool calls. Neither the scored jobs nor the judges saw the repository's existing evaluation answers as part of their input.
- **Timing.** Durations include host startup, model and tool time, under up to four concurrent processes. These measurements describe this machine and run. No latency guarantee or monetary cost can be inferred. CLI token counts can include cached context and repeated tool turns.

## How we scored

Two agents contributed initial task ideas for the main study. The operator edited and added tasks, checked for overlap with past examples and fixed the prompts, four observable criteria for each task, two repetitions, random order, assignment and aggregation before each study began. Local hashes protect against later changes to those files. No independent public timestamp was used.

Two fresh AI reviewers per study received the task, four criteria and four anonymous responses per task. The second packet reversed the first packet's order, with different random IDs. Each reviewer separately assessed each criterion for each answer. They saw no group key, run metadata or other review. They received instructions to accept equivalent solutions and give no credit for unsubstantiated, contradictory or missing content. Length, labels and vocabulary carried no bonus. Each supplied four bits and a short reason. Both score files were sealed before joining to the key. The operator could see the assignment. Style can still suggest the condition, and model reviewers can share biases. There were no human judges.

Each `1` earns a point in rubric order. Average the two reviewers, then average the two attempts within a question. Equal weight per question. A win means a higher mean on that question. No tie-break, adjudication, exclusion or statistical significance claim. A small difference may reflect scoring noise. Agreement is the number of identical binary judgments on the same answer, including easy passes. High raw agreement with mostly positive marks is weak evidence of reliability. Word limits are checked separately using whitespace splits for English and non-whitespace code points for Chinese, including punctuation and Markdown.

## Inspect and reproduce

Run from the repository root. Python 3.9+ is sufficient. These commands make no model calls. Use a fresh destination for the HTML file.

```sh
python3 -B tools/paired.py
python3 -B tools/paired.py --followup
python3 -B tools/paired.py --case 05
python3 -B tools/paired.py --case 15
python3 -B tools/paired.py --json
python3 -B tools/paired.py --html ../paired-review.html
python3 -B -m unittest -v test_paired
```

| Record | Main | Follow-up |
| --- | --- | --- |
| Inputs, routing and criteria | [Protocol](protocol.json) | [Protocol](followup/protocol.json) |
| Final text, timings and command counts | [Answers](records.json) | [Answers](followup/records.json) |
| Blinded scores | [A](A.json) · [B](B.json) | [A](followup/A.json) · [B](followup/B.json) |
| Pairing and label key | [Key](key.json) | [Key](followup/key.json) |
| Computed totals | [Results](results.json) | [Results](followup/results.json) |
| File digests | [Manifest](manifest.json) | [Manifest](followup/manifest.json) |

Each `job` is a random local code, unrelated to host session IDs. Rebuild each judge's packet by taking the key's `order` for A or its reverse for B, replacing each job with its respective anonymous ID and final text, and grouping by question. Only outer whitespace was stripped from final answers. The command fields describe observable shell activity. `named_refs` identifies filenames in commands, without proving which sections were consumed. Logs, account paths and provider session identifiers are excluded.

To run a new trial, use fresh projects without competing skills and independent sessions. Export the tested runtime with `python3 -B pm.py pack ../pm-export`. Keep the protocol, key, prior outputs and scores outside each answering directory. Use the same model and effort for both arms. For each synthetic prompt, the original CLI used `codex exec --ignore-user-config --ephemeral -s read-only -m gpt-6.3-astra -c 'model_reasoning_effort="low"' --disable apps --disable memories --disable multi_agent --disable skill_search --enable skip_host_skill_discovery --json -` with the account-local duplicate excluded separately. The discovery flag was experimental. A fresh generation needs an authenticated provider, can consume usage and may differ. Use new anonymous IDs and withhold the mapping until the new reviews are locked.

The older [four-group trial](../trial.md) remains a separate protocol. No results here fill in that matrix.
