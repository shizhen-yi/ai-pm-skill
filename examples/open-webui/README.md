# One fewer review. Ready to launch?

[中文](README.zh.md) · [Read the skill](pilot-release-review.md) · [Check the numbers in a browser](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab)

Try a two-turn release review. Then, if you need to debug a surprising answer, check what Open WebUI actually sent. This standalone Markdown example uses no M6 scripts or project memory.

## Try it with your model

1. Open [pilot-release-review.md](pilot-release-review.md) on GitHub and choose **Download raw file**. Keep the filename.
2. In Open WebUI, go to **Workspace → Skills**. Open the menu next to **Create**, choose **Import** and select the file. Check that the ID is `pilot-release-review` and the action is **Create**. Choose **Import selected**. If that ID already exists, check the existing skill first.
3. Start a new chat with a model you already use. Type `$pilot` and choose `pilot-release-review` from the list. Send the following message.

> Can we launch? Monthly baseline 3690. Pilot fixed cost 1230 plus 9.50 per review, 159 reviews. Minimum monthly savings 950. Requirement and acceptance agree on staff editors only and results within 2 minutes. Release draft says all registered authors within 150 seconds. Show the margin and identify the conflicts.

In the same chat, without selecting the skill again, send this follow-up.

> Change only the review count to 158. What changed and what still blocks launch?

| Reviews | Monthly savings | Margin over 950 | Release draft |
| ---: | ---: | ---: | --- |
| 159 | 949.50 | −0.50 | Fix audience and deadline |
| 158 | 959.00 | +9.00 | Same two fixes |

The budget flips because `3690 − 1230 − 159 × 9.50 = 949.50` and a single review costs 9.50. The draft still needs to say **staff editors only** and **within 120 seconds**. Ask where each number came from if the model recommends launching. To [check it locally](../../README.en.md), run `python3 -I -B tools/try_review.py` from the repository root, then repeat with `--reviews 158`.

## Did the full skill reach the model endpoint?

A good answer alone cannot tell you. [probe.py](probe.py) stands in for a model and reports two observations about the current request. It makes no predictions. Use an isolated test instance on the same machine as the probe, with synthetic chats only. The probe receives the request in memory and does not log it. Open WebUI can store chats separately.

1. Save `probe.py` next to the unchanged `pilot-release-review.md`. With Python 3.9+ in that directory, run `python3 -I -B probe.py`. It prints a loopback base URL ending in `/v1`.
2. In a **disposable** Open WebUI server running directly on that host, use the printed URL for an OpenAI-compatible connection. Use a dummy value such as `local-test-only` if a key is required. Keep the probe as the only model provider in that instance. A remote server or a container has a different loopback address.
3. Import the file as above. Choose **Local delivery probe**. Send the first message once without selecting a skill. In a **new chat**, repeat it with the skill selected, then send the follow-up. Read the two flags in each reply. Press Ctrl+C in the terminal and discard the test instance when done.

Our local check used Open WebUI 0.14.3, the native tool path and one private skill.

| Chat request | Catalog entry | Full skill text |
| --- | --- | --- |
| New chat, no selection | yes | no |
| New chat, explicit selection | yes | yes |
| Follow-up in that chat | yes | yes |

The first flag looks for the ID in a matching `list_available_skills` result. The second checks for the complete file in a matching `view_skill` result or in a system message. Quoting the file in a user message cannot turn it on. Earlier tool results can travel with the conversation, so a positive follow-up does not imply a second load.

This narrow check expects the original ID, text and message format. Edits, pagination, other tool settings or other versions can change the flags. A real model may request a skill on its own. See [Open WebUI Skills](https://docs.openwebui.com/features/skills/) for the available modes.
