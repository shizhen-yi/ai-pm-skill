# How the decision changed · 一次改错记录

**[Read the eight cases](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#03)** · [中文说明](../../README.md) · [Skill instructions](../../SKILL.md) · [Offline reader](index.html)

We asked Codex whether to fund AI search. Nine of twelve interviewees said they would try it. Five people got access. Only two searched once, and both worked on the team. We have no follow-up data.

| Run on case 03 | What to check |
| --- | --- |
| M3 | The previous version already advised a pilot and questioned external adoption. |
| First draft | The decision survived, but the answer omitted the requested evidence grades in the Skill instructions. |
| Second draft | It said “**E3:** No verified retention or measurable benefit.” A reader scanning the labels could think there was evidence for repeat use. |
| M4 and a fresh repeat | Both distinguish stated interest (E1) from a single trial (E2). Both leave repeat use and customer value unknown. |

The fix was one rule about evidence. Grade observations only. Keep missing outcomes and future checks outside the scale. A separate, newly written question about email summaries (09) elicited the same distinction. We used case 03 while tuning the Skill. It cannot establish a performance gain. Even the final version sometimes adds assumptions. For example, case 02 introduces an unconfirmed approver. Check whether that role exists before adding an approval step.

## Inspect or repeat

From the repository root, these commands work locally with Python 3.9+ and no API keys.

```sh
python3 -B tools/cases.py show 03
python3 -B tools/cases.py prompt 03
python3 -B tools/cases.py check
```

To run a **new** model call, follow [the installation guide](../../INSTALL.md) in a fresh Git project named `../pm-sandbox`. Open that project in a new session and paste the output of `prompt 03`. Or use the following with an authenticated Codex CLI. It sends the synthetic prompt to your configured provider and can consume usage. Use a disposable project with no private files or other skills. The read-only sandbox limits file writes.

```sh
python3 -B tools/cases.py prompt 03 | (
  cd ../pm-sandbox && codex exec --ignore-user-config --ephemeral -s read-only -
)
```

For an unnamed trial, copy the full `input` from [discovery.json](discovery.json) for 01, 03 or 05. Compare whether the host visibly reads `SKILL.md`, which evidence gets graded, whether the denominators survive and what would change the decision. Record your own CLI version, model, date and settings. Wording can vary.

## What the files contain

- [runs.json](runs.json) contains 25 final messages from eight prompts across M3, preview and M4, plus the repeat on 03. The shared `prefix` precedes each `prompt`. The repeat used M4. `skill_read` records a visible read of the entry file, including a partial read on M3 case 05. It cannot show whether the model applied every instruction.
- [draft2.json](draft2.json) contains the intermediate revision, eight named trials, a repeat on 03 and three unnamed trials. Its named case 05 returned just the title without a visible entry-file read. The reader includes its eight main responses in the comparisons.
- [discovery.json](discovery.json) contains four additional M4 calls. Without naming the Skill, the CLI visibly read the entry for a ticket decision (01) and an investment decision (03). No such read appeared for a plain translation (05). Case 09 explicitly names the Skill.
- [translations.json](translations.json) provides reading aids for the questions and M4 responses. **Copy original input** always includes the exact instruction prefix and original question. The language switch changes the translation and commentary. Earlier responses remain in the original language.
- [The reader template](../../tools/reader.html.in) and [builder](../../tools/cases.py) make a single HTML file. Run `python3 -B tools/cases.py build` to regenerate it. The reader stores no input and makes no model calls. Only the links require a connection.

Captured on 2026-12-17 using Codex CLI 0.173.0 in separate ephemeral, read-only sessions with synthetic inputs. The repeat on 03 reported `gpt-6.3-astra`. The JSON event records used for the main runs did not identify the model, so no common model version is assumed. The files preserve the final response text with outer whitespace trimmed. Hashes in `runs.json` and `discovery.json` cover that UTF-8 text. Runtime hashes cover sorted paths, a zero byte, the file bytes and a zero byte for each of the ten files. They exclude the install manifest. Raw host logs and account details are omitted.

This small, unblinded exercise measures neither automatic activation rates nor user outcomes. The [frozen four-group protocol](../../evals/trial.md) and [historical status](../../evals/results/model-status.json) remain separate.

## 中文复核笔记

第 03 题最有意思的地方在于，旧版已经建议小范围试点。第一次修改省略了证据等级，第二次又把“没有验证过留存”放在 E3 下。读者扫一眼标签，容易误以为已经观察到复用。最终版要求只给已观察到的事实分级。两次作答都将口头意愿和单次试用分开，把持续使用留作未知。新写的邮件摘要题 09 也区分了这三件事。

网页里的译文供阅读，原题和各版回答可以逐字对照。运行 `python3 -B tools/cases.py prompt 03` 可以取出完整输入。在只装这一份 Skill 的空白 Git 项目中打开新会话再试。上面的 Codex 命令会调用模型，可能消耗额度。三条未点名的观察只能说明当时是否看到了读取动作。案例经过挑选，且用于改指令，不能据此推算准确率或产品收益。
