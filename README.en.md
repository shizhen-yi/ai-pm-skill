# AI PM · A product review Skill for Codex

**[Build a decision memo →](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html#own-title)** · [Try the English case](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html) · [Offline HTML · choose “Download raw file”](https://github.com/shizhen-yi/shizhen-yi/blob/main/docs/offline/decision-memo.html)

Someone mentions a colleague in a meeting. The draft Jira ticket quietly makes that person the owner. Would you let it through?

Select **Try the meeting example**. The [exported memo](examples/meeting-memo.md) holds automatic writes because nobody accepted the task.

1. Enter `TBD` under **Which role is accountable?** and select **Build my memo**. Your wording stays in the file. The role still counts as missing.
2. Suppose the host agrees to own it. Enter `Meeting host` and rebuild. The draft is ready for human review. The form cannot check whether the host really agreed.

The browser tool runs locally without Jira or a model. It checks for blanks and common placeholders. Change any field and the previous export is cleared. Use **Clear inputs** to switch from the example to your own scenario.

[Browse the exercise source](https://github.com/shizhen-yi/shizhen-yi/tree/main/docs/ai-pm) · [Discuss when to recheck permissions](https://github.com/openai/codex/discussions/68739)

**[Explore four decisions](https://shizhen-yi.github.io/shizhen-yi/ai-pm/)** · Chinese interface · [简体中文](README.md) · [Skill instructions](SKILL.md)

Should AI create tickets in Jira as soon as a meeting ends? This Chinese-language Skill helps a product team weigh evidence, identify missing permissions and choose the next experiment.

## Follow a fictional review in English

1. **A team asks for automation.** Find the last missed action item and ask who could verify its owner.
2. **Nobody can check or trace the write.** Pause automatic ticket creation. Measure the cost of mistakes and manual entry.
3. **Four of six records show manual re-entry.** Try a local draft and measure review time. A human still decides what gets filed.
4. **Two counterexamples change the question.** The group never agreed who owned the task. Try confirming unresolved items before the meeting ends.

The [case and evidence](examples/meeting-to-jira.md) use synthetic material. This repository has no Jira connection and takes no action on a business system.

## Run the offline checks

Use Python 3.9+ at the repository root.

```sh
python3 -B pm.py demo
python3 -B pm.py check
python3 -B -m unittest discover -v
```

To inspect the runtime, use `python3 -B pm.py pack ../pm-candidate` with a fresh destination. The package includes the Skill and references. Loading it into a host is a separate step.

## Evidence and limits

A local Qwen3 4B pilot produced complete responses in 47 of 48 scenarios after a second attempt on truncated responses. Completeness measures truncation only. Independent two-person review and live Skill discovery remain unverified. See the [evaluation protocol](evals/protocol.md), [mock scoring form](https://shizhen-yi.github.io/shizhen-yi/ai-pm/grade.html) and [provenance](PROVENANCE.md). No open-source license has been specified.
