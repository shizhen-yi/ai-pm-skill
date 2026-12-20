# Check savings and compare three drafts

[Download the offline reader and scripts](https://github.com/shizhen-yi/ai-pm-skill/releases/tag/review-lab-v2) and open START.md in the extracted folder, or use the full repository.

## Reopen your draft

1. Open [Before you sign off](https://shizhen-yi.github.io/shizhen-yi/ai-pm/sign-off.html?lang=en) or `Sign-Off.html` in the extracted kit. Change **Who gets access?** to **Staff editors only**. Leave the time limit at 150 seconds. Make your call, then save the JSON.
2. Open the [calculator](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab) or `AI-PM-Review.html` in the kit. Choose **Open review JSON**. The 158 drafts save 959.00. Only the response time differs.
3. Select 120 seconds and save a new file. All three checks now pass. At 159 drafts the monthly savings miss the target by 0.50. A person still decides whether to ship.

The reader opens UTF-8 JSON up to 8 KiB from these two exercises, including earlier budget exports. All five numbers must fit the browser limits. Only the fictional requirements and four combinations of the two release terms are supported. The page does not send your file or decisions anywhere. A rejected file leaves the form untouched. **Reset** returns to 159 reviews, all registered authors and 150 seconds. For other document text or finer precision, use the Python runner.

## Try the budget example

Try the [budget calculator](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab). Set cost per review to 12.50 and select **One over · 121**. You will see 947.50 saved, 2.50 below target. Choose **Save review input · JSON**. The file includes your five numbers plus three fictional excerpts. Keep it private. Leave required reviews in place when exploring costs.

Save the file as `review-input.json` one folder above the repository. From the repository root, run the first command. For the second, change only the count. The budget now passes, but the release still disagrees with the requirements about access and timing. The examples below assume a POSIX shell and Python 3.9+.

```sh
python3 -I -B tools/try_review.py --input "../review-input.json"
python3 -I -B tools/try_review.py --input "../review-input.json" --reviews 120 --json
```

The browser takes up to 10 whole digits and two decimal places per amount. Larger values or finer precision require the local runner. From a full source checkout, generate an offline calculator with the same controls by running `python3 -I -B tools/workflow.py --html ../workflow-review.html` with a new output path. Open the file and choose **Try the math**.

## Try three edits

Start again from [the original fictional input](../examples/review-input.json), with a unit cost of 9.50.

1. Start with the sample at 159 reviews. The monthly saving is 3,690 − 1,230 − 159 × 9.50, or 949.50. The 950 target is out of reach at that volume.
2. Use `--reviews 158`. It overrides the count for one run. The saving rises to 959.00. The audience and deadline still differ in the release draft, so the combined result stays `review`.
3. For a hypothetical corrected draft, set `release` to the same text as `acceptance` and run with 158 again. Expect `checks_passed`. The example covers only the declared fields. Review real changes with their owners before deciding what to publish.

## Input contract

Provide one UTF-8 JSON object up to 1,000,000 bytes with exactly these keys. Use the same period and currency throughout.

| Key | What to enter |
| --- | --- |
| `baseline` | Previous total cost, as a decimal string |
| `fixed_cost` | New fixed cost, as a decimal string |
| `per_unit` | Additional cost per review, as a decimal string |
| `target` | Minimum acceptable saving, as a decimal string |
| `reviews` | Nonnegative integer, up to 20 digits |
| `prd`, `acceptance`, `release` | Three nonempty strings. Put each field on a separate line using `\n` inside JSON. |

Amounts must be nonnegative with up to 20 integer and 12 fractional digits. Omit commas, currency symbols and exponents. Each document uses the same requirement ID and field names. For example, `REQ-1 deadline: 2 min` and `REQ-1 deadline: 120 s` compare equal. Preserve conditions and inequalities when preparing the rows. The [field comparison](../references/workflow.md) uses numbered lines in these inputs. Check the original prose separately for omitted conditions.

The process exits with 0 when it computes a result, including `review`. Invalid input exits with 2. In JSON, `meets_target` covers cost alone. `status` becomes `checks_passed` only if savings meet the target and the three documents agree. If `max_reviews` is null, `feasible` distinguishes a zero marginal cost with no limit from a target that cannot be met. The summary defaults to English. `--lang zh` changes the prose. JSON field names stay the same.

This runner reads local data. It never installs a Skill, writes a journal, contacts a service or approves a release. The report includes source values and may contain sensitive text. Keep the file and results local.

## 接着核对刚才的发布稿

1. 打开[签字练习](https://shizhen-yi.github.io/shizhen-yi/ai-pm/sign-off.html?lang=zh)或离线包中的 `Sign-Off.html`。把权限改为仅限本社编辑，保持 150 秒。做出决定，保存 JSON。
2. 打开[预算页](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=zh#lab)或包中的 `AI-PM-Review.html`。选择「打开复核 JSON」。158 篇省 959 元，只有时限和要求不一致。
3. 把时限改为 120 秒，再次保存，三项都通过。若改为 159 篇，离节省目标还差 0.50 元。是否上线仍由人决定。

只读取两种练习导出的 UTF-8 JSON，最大 8 KiB，兼容旧版预算页导出。仅支持页面金额范围和这组虚构文档的四种发布条款组合。页面不发送文件或判断。文件不符合要求时保留当前输入。「重置」回到 159 篇、所有注册作者、150 秒。自定义文本或更高精度请用 Python 脚本。

## 用自己的数据复核

[下载离线试算和脚本](https://github.com/shizhen-yi/ai-pm-skill/releases/tag/review-lab-v2)，解压后从 `START.md` 开始，也可以用完整仓库。

打开[预算试算](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=zh#lab)，把每件复校费改成 12.50 元，点“多一件 121”。月省 947.50 元，差 2.50 元。点“保存复核输入 JSON”，把文件存到仓库上一级目录，保留文件名 `review-input.json`。文件含五个输入数字和三段虚构文档，请勿公开上传。

在仓库根目录运行第一条命令。第二条只把复校量改为 120 件，费用达标，开放人群和时限仍有差异。实际执行时应保留必要的复校。

```sh
python3 -I -B tools/try_review.py --lang zh --input "../review-input.json"
python3 -I -B tools/try_review.py --lang zh --input "../review-input.json" --reviews 120
```

网页金额的整数部分最多 10 位，小数最多 2 位。需要更高精度请使用脚本。在完整源码仓库中运行 `python3 -I -B tools/workflow.py --html ../workflow-review.html` 可生成离线试算页，输出路径须为新文件。打开后点“试算上限”。

以下沿用[原始样例](../examples/review-input.json)，单价为 9.50 元。

- 同一周期、同一币种下，`baseline` 是旧方案总成本，`fixed_cost` 是新方案固定成本，`per_unit` 是每件复核成本，`target` 是最低节省额。四项都用非负十进制字符串，整数部分最多 20 位，小数最多 12 位。`reviews` 用不超过 20 位的非负整数。
- `prd`、`acceptance`、`release` 分别对应需求、验收和上线稿。每行只放一个字段，用 `\n` 分行，例如 `REQ-1 时限: 2 分钟` 和 `REQ-1 时限: 120 秒` 视为相同。三个文档使用一致的编号和字段名。结果中的行号指输入文本，仍需回到原稿检查遗漏的限定词。
- 把复核量改成 158，示例能节省 959 元，但上线人群和时限仍有两处差异。模拟修订时，可让 `release` 和 `acceptance` 的示例文字相同，再以 158 件复测。此时会显示已声明的检查项通过。真实业务变更需要责任人确认。
- `--json` 返回结构化结果。退出码 0 仅表示完成计算，`review` 仍需复核。输入格式错误时退出码为 2。工具不联网、不写决策记录。结果可能含原文，请留在本机。
