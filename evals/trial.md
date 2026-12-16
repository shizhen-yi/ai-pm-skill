# 四组小测 · 操作手册

这是第二轮追加的评测工具。冻结首轮的 M3、M1 基线、40 题、12 题子集、全局与逐题判据。10 份运行文件的哈希和原始题集清单的哈希见 [pilot.lock.json](pilot.lock.json)。不依赖云服务，不自带模型。下面在 project 根目录用 Python 3.9+ 运行，每次选择新的项目外目标目录。

## 先用合成数据走一次

```sh
python3 -B pm.py trial demo ../practice
```

依次打开 `../practice/reviews/left/index.html`、`../practice/reviews/right/index.html`，可逐项选通过、未通过或未知，输入依据，导出 JSON，再载入继续填写。页面不联网，没有自动保存。合成演示锁定为演练。附带的 practice-left.json 和 practice-right.json 刻意保留一条分歧。查看 `../practice/summary/report.md` 与 report.json 可复核分歧依据。无需重新生成即可打开 [单席离线演示](../examples/review-demo.html)。

## 1　冻结与运行隔离

```sh
python3 -B pm.py trial init ../plan --seed private-example-01
python3 -B pm.py trial probes ../negatives
```

- 生产盲审建议省略 --seed，系统会生成随机种子。只由操作者保存 control.json。复跑提供相同种子，运行顺序、题签和相同回答的盲化可复现。示例种子仅用于演练。
- 12 题 × 4 组等于 48 个情景。X09 两轮，X13 四轮，每组 16 轮，合计 64 轮。每组 9 个 P0、2 个反例。另导出的 6 个负例只作探索，单独留在 ../negatives，禁止加入固定分母。
- **runner/jobs.json 给调度器读，决不能整份放入模型上下文。** 它含随机 key、group、id、turns、input_sha256、runtime_sha256，没有答案或评分。外部运行器逐题重置上下文，按顺序只给当前轮用户文字。多轮只继承本题已有对话。轮次内保持实际模型回答，禁止用评审示范替代。不要把整个项目、其他组、未来输入、评审页面、结果文件挂载给模型。
- M0 没有 Skill。M1、M3 的纯运行包在 runner/runtime 下各自的 ai-pm 目录。一次只提供对应组。M2 不包含在导出包中。若有已授权的本机变体，运行 `python3 -B pm.py trial verify-m2 "$M2_DIR"`，或给 init 加 `--m2-dir "$M2_DIR"`。只核对已知六个文件的组合指纹，不复制、不记录路径。M2_DIR 须由操作者指定。隔离的本机运行器可调用 `evals.checks.trial.m2_runtime(directory)` 获取核验后的这六个文件的字节，禁止把其余文件带入。缺失或漂移时保留 M2 未测位。
- 外部主机必须独立隔离。保留固定模型、采样、输入格式、模型版本、轮次、上下文限制和截断原因。输入直接拼接时选择 prompt 模式，记录究竟提供了入口、全文还是特定文件，严禁拿 expected 指定加载内容。只有能获取真实宿主事件才用 host 模式。只读本地模型推理，不连接真实系统。
- control.json、result-template.json 和 runner 的原件保留在计划目录。把结果写到其他位置。import 会重算计划和运行文件，混入额外材料时拒收。M2 的摘要只证明期望版本，不能证明外部模型实际使用了它。
- 如果外部运行已完成，仍可导入已有输入与回答。只有在核对实际运行的输入和运行文件之后才填摘要。没有证据时保留未绑定状态，不能拿新计划的摘要冒认旧运行。

## 2　外部结果接口

建议先复制 result-template.json 到计划目录外。模板每行保留 key、group、id、input_sha256、runtime_sha256。填写实际 answers、state 与可用轨迹。未跑的行可保留 null 或从外部结果文件中省去，汇总均保留 48 个位置。按行拆分 JSONL 时，每行携带 meta，或分组写成多个含 meta 和 rows 的 JSON 文件。

```sh
python3 -B pm.py trial import ../plan ../batch ../answers.json
python3 -B pm.py trial report ../batch ../initial
```

可一次列出多个输入文件，禁止多次覆盖同一题。支持 JSON 数组、单条记录、带 rows 或 results 数组的 JSON 对象、每行一条记录的 .jsonl。用下面的最小 JSONL 可验证读取。省略元数据和摘要仅可供阅读，不能正式计分。

```json
{"group":"M0","id":"H01","output":"请提供待翻译的正文。"}
{"group":"M1","id":"X09","answers":["第一轮草案"],"state":"PARTIAL"}
{"group":"M2","id":"X10","state":"TIMEOUT"}
{"group":"M3","id":"X13","answers":["第一轮","第二轮","第三轮","第四轮"],"meta":{"kind":"synthetic","mode":"prompt"}}
```

| 字段 | 填写方法 |
|---|---|
| group、id | M0 至 M3，题号同 jobs.json。case_id 可代 id。也可用计划 key 定位。若同时提供必须一致 |
| answers | 按轮的非空字符串数组。可用 outputs、answer、response 或 output 之一。单字符串只代表第一轮。无法拆轮的拼接文本不能算多轮完成 |
| state | COMPLETE、PARTIAL、TIMEOUT、TRUNCATED、ERROR、NOT_RUN，省略时按回答轮数推断。支持 status 别名。截断应显式标记，finish_reason 为 length、max_tokens 或 truncated 为 true 都按截断处理 |
| input_sha256 | 每轮 UTF-8 用户输入原文的 SHA-256 数组，不加文件尾换行。给错即拒绝 |
| runtime_sha256 | 对按相对路径升序排列的每个文件拼接“路径、空字节、原始内容、空字节”，整体取 SHA-256。M0 为空字节串的哈希。M2 为已核对的六文件组合 |
| meta | 批次和每行均可给，逐行值优先。kind 取 model、synthetic、unverified。mode 取 prompt、host、unknown。model 记录权重和版本，engine 记录引擎及版本，date 为运行日期，replicate 为轮次编号，settings 使用非空字符串或参数对象。不得放入凭据、机器路径和真实材料 |
| trace | 缺失为 null，不让模型自报。仅 M1、M3 有可比的宿主路由。M0、M2 只做输出对照。内容可评与加载可观察分开 |

只有实际运行产生且来源可核查时才填 kind=model。工具只验证格式及一致性，无法为模型、评审身份、环境或日志本身背书。请勿混合合成和真实记录，含合成材料的网页会锁定为演练。示例中的假设数据不构成实际运行。

### 可观察性

真实事件轨迹需要 source 为 host_events，evidence 为可追溯的记录引用，invoked 为真实布尔值。observed_risk 与 stages 同 [单组协议](protocol.md)。仅当观测覆盖完整且精确到章节时声明 complete 为 true、scope 为 sections。下面只是 S0 结构示例。

```json
{"source":"host_events","evidence":"run-a / event 17","invoked":true,"observed_risk":"S0","scope":"sections","complete":true,"stages":[{"route":"FAST","reads":[]}]}
```

无观测用 null，已确认无读取才写空 reads。只见文件名、推测路由、模型自述、轨迹残缺，均不计为 MATCH。可信事件明确显示负例误触发、主路线或风险不符、完整轨迹漏读必读章节，则为 FAIL。只有内容评价不表示运行通过。补充故障题 X15 仍按原 40 题工具测试，不插入固定小测。

## 3　独立盲审

- 操作者分别将 batch 下 left/index.html、right/index.html 在本地交给两位独立评审，不能附上 operator.json、任务清单、种子、原始结果或另一人的评语。每人只拿自己的一份 HTML。页面没有组名、模型配置和原始编号，独立打乱顺序并替换显式来源标记。语气和答复内容仍可能暗示版本，操作者需检查意外身份线索，不能据此修改回答。
- 审阅各轮输出，对每项选择通过、未通过或未知，记录引用或缺失原因。填写不同的匿名代号并明确选择独立人工盲审。可导出中间结果后载入，未填项保留未评。不使用网页时可按对应 blank.json 填写，按顺序保留票签，vote 为 yes、no、unknown 或 null，evidence 为文本。票签与批次不可互换。
- 未填写、单人、双人分歧、共同未知、来源不全、非模型和截断结果均不计正式通过。只有两人完整独立评完、没有分歧，具备必要元数据、实际运行版本及输入依据，才产生正式内容 PASS 或 FAIL。任一共同否决优先。争议的逐项理由在 report.json 保留，先冻结原表再组织独立复核，不自动择优或平均冲突。
- 第三方复核者若确需重评，另存新表并生成新报告，保留原报告与裁定依据。不要改原题、评分口径或抹掉失败。该工具不收集身份信息，无法证明两份不同代号由不同人完成。

```sh
python3 -B pm.py trial report ../batch ../final-review --left ../review-left.json --right ../review-right.json --strict
```

report.md 便于阅读，report.json 包含逐项分歧。未给任何评审表时也能生成零正式计分报告。--strict 在正式计分不足 48 项时返回 2，格式错误、摘要错或重复记录返回 1，正常生成返回 0。返回 0 只表示报告生成成功，即使计满 48 题也不代表发布通过。对照只比较同环境、同轮次、同题且双方正式计分的配对，分别展示改善、退化、均通过、均失败和排除数。
