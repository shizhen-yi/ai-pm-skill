# Check savings and compare three drafts

Copy [the fictional input](../examples/review-input.json) to a local file outside the repository. From the repository root, run the first command for a summary or the second for a machine-readable result. The examples below assume a POSIX shell and Python 3.9+.

```sh
python3 -I -B tools/try_review.py --input "../my review.json"
python3 -I -B tools/try_review.py --input "../my review.json" --reviews 158 --json
```

## Try three edits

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

## 用自己的数据复核

把[虚构样例](../examples/review-input.json)复制到仓库外，文件名可用 `我的复核.json`。在仓库根目录运行下列命令。

```sh
python3 -I -B tools/try_review.py --lang zh --input "../我的复核.json"
python3 -I -B tools/try_review.py --lang zh --input "../我的复核.json" --reviews 158
```

- 同一周期、同一币种下，`baseline` 是旧方案总成本，`fixed_cost` 是新方案固定成本，`per_unit` 是每件复核成本，`target` 是最低节省额。四项都用非负十进制字符串，整数部分最多 20 位，小数最多 12 位。`reviews` 用不超过 20 位的非负整数。
- `prd`、`acceptance`、`release` 分别对应需求、验收和上线稿。每行只放一个字段，用 `\n` 分行，例如 `REQ-1 时限: 2 分钟` 和 `REQ-1 时限: 120 秒` 视为相同。三个文档使用一致的编号和字段名。结果中的行号指输入文本，仍需回到原稿检查遗漏的限定词。
- 把复核量改成 158，示例能节省 959 元，但上线人群和时限仍有两处差异。模拟修订时，可让 `release` 和 `acceptance` 的示例文字相同，再以 158 件复测。此时会显示已声明的检查项通过。真实业务变更需要责任人确认。
- `--json` 返回结构化结果。退出码 0 仅表示完成计算，`review` 仍需复核。输入格式错误时退出码为 2。工具不联网、不写决策记录。结果可能含原文，请留在本机。
