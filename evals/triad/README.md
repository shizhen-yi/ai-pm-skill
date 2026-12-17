# Do tighter product instructions help?

**[Read three anonymous answers](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#06)** · [English task](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#11) · [Three practical checks](../../examples/recovery-review.md)

**No overall gain in this study.** With M5 the same model did better on some previously seen failure modes, but scored one point below the direct baseline on 12 fresh tasks. We kept M4 as the default and made the two alternatives opt-in.

| Condition | Content points | Attempt 1 / 60 | Attempt 2 / 60 | Within length | Median elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 117 / 120 | 58 | 59 | 22 / 24 | 12.31 s |
| M4 | 116.5 / 120 | 57.5 | 59 | 20 / 24 | 15.31 s |
| M5 | 116 / 120 | 57.5 | 58.5 | 18 / 24 | 14.35 s |

- M5 tied plain answers on ten tasks and lost two. Its mean gap was −0.042 points out of five. Omitting any one task left the gap between −0.045 and −0.023. Against M4 it won one, tied nine and lost two, with a mean gap of −0.021.
- The two AI judges agreed on 351 of 360 checks. Judge A gave plain, M4 and M5 117, 116 and 115 points. Judge B gave all three 117. High scores left little room to distinguish conditions. The sample gives no basis for ranking general ability.
- [Task 06](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#06) exposed a gap between listening to an audio asset and checking whether the correct subtitle, audio track and release configuration are paired. In [task 11](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#11), one reviewer wanted a numeric threshold. The M5 answer used measurable comparisons to the existing baseline. That deduction is debatable. Both original marks are preserved.
- [Task 05](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#05) shows a shared weakness. All three conditions lost credit on the customer-support escalation criterion. Perfect scores on the permissions tasks did not distinguish the Skill from the baseline.

## 中文结论

新题上没有证据表明 M5 优于普通回答。两次作答和两位评审的原始结果都保留。M5 对普通组 0 胜 10 平 2 负，对 M4 为 1 胜 9 平 2 负。逐一删除任意一道题，M5 相对普通组的均分差仍为负。第 06 题扣在发布配置与素材的交叉复核，第 11 题有一位评审认为相对基线的条件不够明确。另一位在三组给出了相同总分。因此保留 M4 为默认版。

这次有三个值得带走的检查。涉及数字时，把业务目标反推成能操作的变量，并核算越界后的第一个值。出了故障时，问已经产生的外部后果由谁补救。权限发生变化时，在原会话、旧路径上重测当下能看见什么。见[逐项复核示例](../../examples/recovery-review.md)。

两版实验指令与三组比较使用相同的参考文件。主测由两位 AI 分别匿名打分，未作人工盲评。旧题复测和揭盲后的修订都不能当成新的独立测试。

## The shorter M5.1 revision

After unblinding, we trimmed the entry from 10,675 to 5,924 bytes. It sets a writing budget, distinguishes login from current access, and asks who corrects external effects. It also directs the reviewer to check the source, release configuration and user-visible output together.

**Known prompts only.** The [30 M5.1 responses](diagnostic.json) are available alongside the original answers in the reader. All 24 repeats of the main prompts stayed within the limit, up from 18 for M5. All six earlier-case responses also fit. None received a blind content score.

- On 06 both replies checked the release configuration and actual playback. On 16 both required a current permission check at each view or download and followed up on copies.
- On 17 both gave the correct limit of 62. Only one verified the cost one step above it. On 14 both stopped the queue and checked unknown receipts, but neither explained how to reconcile an existing duplicate. Short replies can still leave a recovery step out.
- On 05 the escalation path for support remained unclear. A check for the next review time alone cannot tell an agent whom to contact.

中文复核中，M5.1 对 12 道已见题的 24 份回答全部符合篇幅限制。权限题两次都写到了每次访问重验当前范围。两次都算出了最多 62 次，但只有一次复核了 63 次为何不达标。重复邀请一题仍漏写已发重复凭证怎么处理，不能认定事故补救已经过关。


## A separate blind check of M5.1

[Read the 24 responses and both sets of marks](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#brief) · [Protocol](brief/protocol.json) · [Assignment](brief/key.json) · [Records](brief/records.json) · [Judge A](brief/A.json) · [Judge B](brief/B.json) · [Totals](brief/results.json)

After freezing M5.1, two other sessions drafted three new short requests each. The operator checked the questions and refined ambiguous facts and criteria, including what occupies a seat and how to measure reserve capacity. The runtime stayed fixed. The same generation and review procedure described below was used with a new pair of AI reviewers, two conditions and four replies per question. This follow-up was designed after seeing the first results. Keep its six tasks separate.

| Condition | Points | Attempt 1 / 30 | Attempt 2 / 30 | Within length | Median elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plain Codex | 51 / 60 | 26 | 25 | 12 / 12 | 9.94 s |
| M5.1 | 51.5 / 60 | 26.5 | 25 | 12 / 12 | 11.43 s |

M5.1 won two tasks, tied two and lost two. The reviewers agreed on 111 of 120 checks. One scored the comparison 54 to 53, the other 49 to 49. Omitting one task at a time moves the mean gap from −0.10 to +0.15 out of five.

- On 04 the first guided reply explicitly stated that the warehouse had no picking record. Both plain replies omitted that detail. The second guided reply also omitted it, but one judge accepted the answer. Without task 04 the totals are **42 to 43**, favoring plain responses.
- Both groups stopped an unauthorized scheduled export on 02 but missed parts of the audit plan. On 05 both M5.1 replies left out a direct comparison of pass rates. On 06 a judge wanted an explicit login check despite the use of authorized and unauthorized test accounts. We retained these judgments.

六道独立新题，M5.1 得 51.5/60，普通组 51/60。两组各有 12 份回答，全部符合篇幅。M5.1 两胜、两平、两负。去掉第 04 题，M5.1 为 42/50，普通组为 43/50。这批数据不足以支持默认升级。


## What changed in the Skill

We took three problems from the [earlier comparison](../paired/README.md) and revised only `SKILL.md`. M4 and M5 share the interface and eight reference files.

* **Quantitative decisions.** When a target is given, work backwards from the shortfall to one variable the team controls. Check units, discrete rounding and the first value that fails. Separate calculated boundaries from policy choices.
* **Recovery.** Stop further harm. Reconcile successful, failed and unknown outcomes separately. Explain how to correct or communicate what has already happened outside the system. A code rollback has limited reach.
* **Authority.** Check the current permission on every relevant action. Deal with old grants and outstanding copies. Test a permitted path, a denied path and the previous session after revocation.

### Development checks, excluded from scoring

The requests from the preceding follow-up were reused **only** to see whether M5 addressed specific misses. Two new responses per request. These six answers had no blind scores.

| Previous task | What appeared in both M5 responses | Remaining caveat |
| --- | --- | --- |
| 14 · Invitations | Stop the queued retry, distinguish 70 delivered, 20 unsent and 30 unknown, check for duplicates across midnight and contact authors if duplicates arrived. | A notification alone may leave multiple invitations active. Whether a duplicate can be withdrawn is unknown. |
| 16 · Store reports | Invalidate old links, require authentication on every view or download, test denial after revocation and contact holders of downloaded copies. | Only one explicitly required rechecking current scope at every request. Deletion requests do not establish removal. |
| 17 · Weekly cost | Both identified a maximum of 62 follow-ups and checked savings of 504 at 62 versus 496 at 63. | The boundary assumes all other inputs stay fixed. |

## Test design

The model was `gpt-6.3-astra` at low reasoning effort in Codex CLI 0.173.0. This compares direct answers with two ways of guiding the **same** model. It measures the delivered answer. Automatic discovery, speed in production and downstream value were outside the study.

1. Three separate author sessions produced four synthetic tasks each. The operator fixed the M5 entry file **before opening the drafts**. Before collecting answers, the operator checked the tasks, corrected ambiguous inputs, added missing source material and refined criteria. For example, the original capacity example would never hit its cap. The final one does. The candidate was unchanged. The operator reviewed the tasks. There was no outside exam administrator.
2. The [protocol](protocol.json) fixes the prompts, five equally weighted criteria per new task, scoring plan and runtime digests. The [assignment](key.json) fixes job order and two anonymous codes per answer. Both were hashed locally before calls began. A local hash does not establish an independent public timestamp.
3. Each trial used a new Git directory and an ephemeral read-only session. The plain condition asked for a direct answer without skills or tools. Each guided directory contained the ten files of exactly one version. Its complete entry was supplied inline using the same wrapper for both versions. The model could read local references. The question and the shared instruction were identical across conditions. The treatment includes the wrapper and access to references. Each question was repeated twice per condition, in random order. At most four answer processes ran concurrently.
4. The operator verified the records and assembled two review packets. Each contained the prompt, criteria and six anonymous final answers grouped by task. The second packet reversed the first packet's order, with different codes. No group names, key, call metadata or other review were included. Two separate AI judges each scored all 72 answers. Neither was a human reviewer. The operator knew the mapping. Style could still suggest a group. An AI judge can miss errors or share biases with the generator.
5. Each bit is a judgment in criterion order. `1` means satisfied, `0` means missing, contradictory or unusable. Equivalent solutions were allowed. The review instructions explicitly excluded style, labels, length and presumed provenance. Review files were sealed separately before merging. Disagreements stand. Content points are averaged across the two judges for each answer, then summed over 24 answers per condition. Each task mean also averages both attempts. The 12 tasks are the units of comparison. Repeated answers and individual checks within them are related.
6. Character limits count non-whitespace code points including Markdown and punctuation. Word limits split on whitespace. The median duration includes host startup and local commands under concurrency. Neither measure enters the score. The leave-one-out range simply recomputes the mean gap after omitting each task in turn. It is not a confidence interval.

## Reproduce offline

From the repository root, use Python 3.9+ with no packages or model access. The final command requires a new output filename.

```sh
python3 -B tools/triad.py
python3 -B tools/triad.py --json
python3 -B tools/triad.py --brief
python3 -B tools/triad.py --brief --case 03
python3 -B tools/triad.py --diagnostic
python3 -B tools/triad.py --diagnostic --case 14
python3 -B tools/triad.py --case 06
python3 -B tools/triad.py --case 17
python3 -B tools/triad.py --case 06 --prompt M5
python3 -B -m unittest -v test_triad
python3 -B tools/triad.py --html ../triad-review.html
```

[Responses and timings](records.json) · [Reviewer A](A.json) · [Reviewer B](B.json) · [Raw totals](results.json) · [File digests](manifest.json) · [Verifier](../../tools/triad.py)

`--prompt` reconstructs the exact input for a chosen condition. The verifier checks hashes for each input and trimmed final text. To recreate the two review packets, follow `order` in the assignment for A and reverse it for B. Group by task. Substitute the corresponding A or B code for each local job ID and include only the answer text from the record. IDs are random study codes. There are no host logs, account paths or session identifiers in the dataset. The six development responses are present in the records but absent from `order` and both reviews.

For fresh generation, place only the chosen exported runtime under `.agents/skills/ai-pm` for the guided conditions. Use a clean project for each run and keep keys and scoring material outside it. The local duplicate Skill was disabled with a process-only config override and checked with a separate preflight. The common CLI settings were `codex exec --ignore-user-config --ephemeral -s read-only -m gpt-6.3-astra -c 'model_reasoning_effort="low"' --disable apps --disable memories --disable multi_agent --disable skill_search --enable skip_host_skill_discovery --json -`. The host-discovery option was experimental. Real model calls require provider access and may consume usage. Fresh answers and scores can differ.
