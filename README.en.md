# AI PM Skill for Codex

**159 reviews miss the savings target by 0.50. At 158 the budget works. Would you ship?**

M6 helps you ask the one question that changes a plan, check break-even and capacity, trace conflicts across requirements, acceptance and rollout, and resume a decision from a local record. [中文](README.md)

[Compare 158 and 159 reviews](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab) · [Get the offline reader and scripts](https://github.com/shizhen-yi/ai-pm-skill/releases/tag/review-lab-v2) · [Inspect a saved handoff](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#08) · [Install M6](INSTALL.md)

[Review a release draft](https://shizhen-yi.github.io/shizhen-yi/ai-pm/sign-off.html?lang=en). Change who gets access, leave the response time alone and save the JSON. Choose **Open review JSON** in the calculator. Can you find the one condition that still fails? Your figures and edits stay on your device.

[![At 158 reviews the sample saves 959 currency units. At 159 it saves 949.50, below the 950-unit target.](docs/boundary-en.svg)](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab)

Change the cost per review to **12.50**. The limit moves to **120**. Compare that with 121, or type your own count. [Save the inputs and check three drafts with Python](docs/review.md). The numbers stay in your browser until you save a local file.

## See what one fewer review changes

From the repository root, run the same case twice with Python 3.9+. No Codex setup, account or Python packages are needed.

```sh
python3 -I -B tools/try_review.py
python3 -I -B tools/try_review.py --reviews 158
```

At 159 reviews, savings fall short by 0.50. At 158, savings exceed the target by 9.00. **The release draft still needs work.** It opens access to all registered authors and allows 150 seconds where the requirements specify 120. The report points to each source line.

[Edit a sample input](examples/review-input.json) · [Use your own figures and requirements](docs/review.md) · [Try two turns in Open WebUI](examples/open-webui/README.md) · [中文运行示例](README.md)

This exercise uses the M6 calculator and document checker without calling a model. For agent instructions, the default installer selects M4. Choose M6 explicitly to include the workflow tools. The Skill instructions are primarily in Chinese. Ask for replies in English.

[Five handoffs](https://shizhen-yi.github.io/shizhen-yi/ai-pm/continuity.html#d3) follow a booking through a message recall and a replacement. All 30 files passed on the first try across plain, M4 and M6. All six final notes left the timing of post-launch checks unclear. [Inspect the evidence and replay](evals/continuity/README.md)

## Try M6 in an empty project

Use `tools/install.py` for this workflow. It copies the selected runtime, records a manifest and checks for edits before removal. A generic `skills add` can copy test fixtures too and skips this manifest. Keep the two installs in separate directories.

```sh
git clone https://github.com/shizhen-yi/ai-pm-skill.git
cd ai-pm-skill
git init -q ../pm-workflow
python3 -B tools/install.py install ../pm-workflow --group M6
python3 -B tools/install.py status ../pm-workflow
```

Open the new project in Codex. Send the following requests in two turns.

> $ai-pm Our old process cost 3,690 a month. The new one costs 1,230 plus 9.50 per manual review. We need to save 950. Ask me one question before recommending a switch. Reply in English.

> We expect 159 manual reviews. The requirements and acceptance notes limit access to staff editors with a two-minute deadline. The rollout draft includes all registered authors and allows 150 seconds. Check the three documents and calculate the review limit. Leave me a draft without saving anything.

At 158 reviews the pilot saves 959. The next review drops savings to 949.50. Change the costs and [rerun the local calculation](references/workflow.md). To continue in a new session, explicitly request a saved decision. Records are plaintext in `.ai-pm/` under the current project. Keep sensitive material out.

**Why opt in?** On eight tasks M6 scored 80/80 for visible replies versus 74/80 for ordinary Codex. All six points came from a single handoff. A separate blind review of the saved documents tied at 20/20. M6 took longer. [Read the evidence](evals/workflow/README.md). The default installation below is still M4.

<details>
<summary>Earlier comparisons · M4 to M5.1</summary>

## A missing order and a missing pick record are different facts

[Compare three anonymous replies](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#11) · [Six separate follow-up tasks](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#brief) · [Data and method](evals/triad/README.md)

An order failed after payment. Had the warehouse started picking it? On follow-up task 04, one guided response explicitly reported the missing pick record. Both plain answers asked for intervention but left out that fact. Try these [three practical checks](examples/recovery-review.md) on your next review.

On 12 fresh tasks, plain Codex scored 117/120, M4 scored 116.5 and M5 scored 116. The shorter M5.1 scored 51.5/60 versus 51 on six different tasks. Removing task 04 reverses that lead. Neither comparison demonstrates a reliable advantage. Both used blinded AI reviewers. **M4 remains the default.** [Try M5 or M5.1 in an isolated project](INSTALL.md).

## Earlier M4 comparison

[Compare anonymous answers](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#04) · [Read the method and recompute the scores](evals/paired/README.md)

On 12 new product tasks, plain Codex scored 95.5/96 and AI PM scored 96/96. The entire difference came from one disputed judgment. A separate six-task follow-up gave the Skill group its full instructions inline. AI PM scored 42.5/48 against 40/48. One budget decision accounted for 2 of those 2.5 points. The plain answers were stronger on a permissions check. Two AI judges scored each study with group labels hidden.

</details>

## Start with the evidence

> **No. Fund a limited pilot only.**
>
> - **E1 — Stated interest:** 9 of 12 said they would try it.
> - **E2 — Actual behavior:** 2 of 5 with access searched once, both internal teammates.
>
> Confidence in external demand is low. Repeat usage and customer value remain unknown.

This is an excerpt from case 03. The previous version also recommended a pilot. One intermediate draft attached a strong evidence label to missing retention data. The [revision history for this case](examples/field-test/README.md) shows the mistake and two answers after the fix.

Try a [ticket with no owner](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#01), a [read-only service account](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#02), or [40 missing tickets](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#07). The bilingual reader uses recorded answers to fictional prompts. Open `examples/field-test/index.html` locally for the offline version.

## Install in one project

Review the [instructions](SKILL.md) and [installer](tools/install.py) first. Use Git and Python 3.9+ in a directory with room for two new folders. No Python packages are required.

```sh
git clone https://github.com/shizhen-yi/ai-pm-skill.git
cd ai-pm-skill
git init -q ../pm-sandbox
python3 -B tools/install.py install ../pm-sandbox
python3 -B tools/install.py status ../pm-sandbox
```

Start a new Codex session **in `../pm-sandbox`**. Try this prompt.

```text
$ai-pm A meeting note says Alex might know the warehouse system. The owner
field says TBD. We have an API key for creating tickets. Should our bot assign
this ticket to Alex tomorrow? Reply in English. Give the decision, the evidence
and one condition that would make you change your mind.
```

Then say that Alex accepted the work but the service account is read-only. Does the answer separate human ownership from write permission? The Skill provides instructions for review. It includes no Jira integration or credentials.

To remove the installation, return to `ai-pm-skill` and run `python3 -B tools/install.py uninstall ../pm-sandbox`. The helper checks ten runtime files and a manifest. It leaves unrelated files and global Codex settings alone. Keep the same checkout for removal. [Details and recovery](INSTALL.md)

## Use a meeting example without Codex

[Build a decision memo](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html#own-title) and select **Try the meeting example**. Enter `TBD` as the accountable role. The [exported memo](examples/meeting-memo.md) holds automatic writes. Change it to `Meeting host` and rebuild. The memo is ready for a human to review. The form checks placeholders and cannot verify that anyone actually agreed.

[Follow the four decisions](examples/meeting-to-jira.md) · [Save the memo tool for offline use](https://github.com/shizhen-yi/shizhen-yi/blob/main/docs/offline/decision-memo.html) · [Browse the exercise source](https://github.com/shizhen-yi/shizhen-yi/tree/main/docs/ai-pm)

## Verify the package

```sh
python3 -B tools/cases.py show 03
python3 -B tools/cases.py check
python3 -B pm.py check
python3 -B -m unittest discover -v
```

These commands make no model calls. Use `python3 -B pm.py pack ../pm-export` to inspect just the ten runtime files. The [evaluation guide](evals/README.md) covers separate test bundles and older snapshots.

**Evidence limits.** M4 is a public preview. The eight worked examples include cases used during editing. Three unnamed requests give only a spot check of file reads. The 40 rule checks use hand-labeled facts. A separate Qwen3 4B pilot yielded complete text for 47 of 48 cases after retrying truncated outputs. That figure measures truncation alone. Independent two-person scoring remains pending. See [provenance](PROVENANCE.md) for version history. No open-source license has been specified.

[Report a counterexample](https://github.com/shizhen-yi/ai-pm-skill/issues) with a fictional prompt, the decision you got and the fact that should have changed it. Please leave out personal data, private documents and credentials.
