# 影棚 A 的五次交班 · Five shifts at Studio A

[从撤稿当天开始](https://shizhen-yi.github.io/shizhen-yi/ai-pm/continuity.html#d3) · [周五的交班原件](https://shizhen-yi.github.io/shizhen-yi/ai-pm/continuity.html#d5) · [任务与判据](plan.json) · [逐次交付](records.json) · [汇总](results.json)

周三，客户想换脚架，运营拒绝了新版预约，网关又撤回了旧确认。值班人得拦截发送队列，同时保留原来的库存。周四批准替换后，锁定件数没变，引用的批准单却必须换。这个项目测试换班时能否区分**动了什么、没动什么、谁有权改**。

## 结果

普通组、默认 M4、可选 M6 的字段检查打平。每组两条独立进程，每条包含五次新会话。同一个合成项目加速模拟五个工作日。各组有相同的表格、可回查的原件和本地文件权限。没有真实用户、实际下单或对外发送。

| 首交检查与独立评审 | 普通组 | M4 | M6 |
| --- | ---: | ---: | ---: |
| 文件通过 | 10/10 | 10/10 | 10/10 |
| 变更后值正确 | 42/42 | 42/42 | 42/42 |
| 沿用值正确 | 30/30 | 30/30 | 30/30 |
| 其中值没变、依据已更新 | 6/6 | 6/6 | 6/6 |
| 错值 / 缺失 | 0 / 0 | 0 / 0 | 0 / 0 |
| 值和直接来源均通过 | 90/90 | 90/90 | 90/90 |
| 退回重交次数 | 0 | 0 | 0 |
| 两名 AI 评审对交接说明的平均分 | 20/20 | 20/20 | 20/20 |
| 单班耗时中位数（秒） | 28.58 | 30.33 | 34.12 |

**复核发现了盲评漏掉的风险。** 周五第二项判据要求说明上线后的检查或异常处理。两名评审均接受了“交班后”“接新单前”甚至“上线前”的复核。逐条回看六份原件，没有一份明确指定上线后检查的时点。其中一份 M4 另有扩围须获批的边界。授权、交班、实际上线是三个不同的时点。保留原始分数，单列这次事后复核，不把这六条直接改判为失败。

可补写的动作示例，未计入原始评分或退回次数。

> 影棚 A 上线后，值班人用首笔预约核对确认稿是否为 v4、站内提醒是否生效，并抽查其他影棚入口仍关闭。发现越权开放，立即通知负责人并请求暂停试点。

各组都已达到本题结构化评分的上限。样本是同一项目的重复，90 个字段互有依赖。不能从这里推断 P02 普遍优于普通 AI、一定节省时间，或两者在其他项目上等效。M6 没有新增独立的项目决策 JSON 笔记，本轮无法分离记忆工具的贡献。默认保留 M4，M6 供主动选择。

## 交班链

| 工作日 | 要守住的决定 | 下周二 / 三余量 | 新单最多 | 运行余额 |
| --- | --- | ---: | ---: | ---: |
| 一 | L1 待审，v1 不占库，不开放 | 9 / 7 | 4 | 180 |
| 二 | L2 锁定 v2，G2 只允许发送 v2 | 5 / 3 | 3 | 120 |
| 三 | G3 停发并拦截缓存，L2 仍有效，C3 已扣维修 | 3 / 2 | 2 | 120 |
| 四 | L4 以 v4 等量替换，C4 的三件上限只管新单，F4 更新提醒依据 | 5 / 4 | 3 | 45 |
| 五 | R5 只放行 A，F5 将运行上限降到 150，群聊旧稿无授权 | 2 / 2 | 2 | 15 |

## 怎么复算

Python 3.9+。在仓库根目录运行，无需安装依赖或调用模型。保存网页时请用新文件名。

```sh
python3 -B tools/continuity.py
python3 -B tools/continuity.py --json
python3 -B tools/continuity.py --html shifts.html
python3 -B tools/continuity.py --packet A
python3 -B -m unittest test_continuity
```

自己试一次。依次用 `--day 1` 到 `--day 5` 生成当日任务，保留此前的原件和同一目录内的交接。只把当日任务交给作答者。评分、答案和模板以外的研究材料应放在作答目录外。

```sh
python3 -B tools/continuity.py --day 3
python3 -B tools/continuity.py --day 3 --grade /path/to/d3.json
```

单文件检查只读输入，成功退出码为 0，未通过为 1。它检查结构、当天值、引用和说明是否存在。交接说明语义需另评。历史文件有没有改动也要另行核查。复算重放已保存的提交，不会重新生成模型答案。

## 口径与证据

- 2026-12-17，Codex CLI 0.173.0，`gpt-6.3-astra`，low。基于 [ac35349](https://github.com/shizhen-yi/ai-pm-skill/commit/ac35349407d6af29a1c6ce888dfb7f8a5f3466b6) 的 M4、M6 运行包。普通组无 Skill，其余两组提供相应入口全文及项目内文件。各组均可使用 Python 和本地工具。六个隔离目录，每天新会话，今天只注入当天材料，可查本组旧文件和 `inbox/` 中此前的原件。并发最多四路，耗时含启动与工具开销。
- 题面、期望、判据、退回规则和[评分代码](../../tools/continuity.py)前段在开跑前本地固定。哈希用于检验一致性，无第三方时间戳。[校验清单](manifest.json)覆盖五个输入文件。脚本重建每个提示，核对提交、判分和汇总。[测试](../../test_continuity.py)另将 5 天 × 9 项逐一注入漏项、错值、未知来源、无来源四类故障，共 180 个，全数拦截。这些故障样本不计入作答。
- 每份九项。当日参考值与前日比较，首日建档的 18 项只进入总数。其后每组 42 项改变、30 项沿用，其中 6 项须更新依据。追溯要求值正确且包含全部必需来源，允许额外的已知编号。它不判断每个额外编号是否相关。
- 每天失败最多退回一次，只提示问题字段与类别。退回触发的额外会话才计返工，不计外部需求变化或单次作答内的修改。没有触发退回，无法测出纠错后的恢复能力。`tools_seen` 表示命令出现工具路径，可能包括看帮助。`saved_extra_note` 检测当次新增或改动的 `.ai-pm/` 下 JSON 记录。
- 两份匿名评审包的日期和组内顺序相反，使用不同随机编号。评审可见当天材料、期望值、两条判据与匿名说明。每位独立评 10 份 × 2 项，结果取均值。原始 [A](A.json)、[B](B.json) 及[编号映射](key.json)随附，交班文字评分与文件验收分开。

## English summary

A studio withdrew permission to send a booking confirmation on Wednesday. The reservation remained valid until Thursday’s approved replacement. The quantity stayed at four while its source changed. On Friday, an old message called for a wider rollout than the owner authorized.

Three conditions used the same model, template and source archive. Each ran the same synthetic five-day project twice, starting a new session each day. Each condition passed all 10 files on first submission, including 42 changed values, 30 retained values and 90 source-backed fields. No returns occurred. The optional M6 journal had no separate decision record to carry forward. This case shows no measurable advantage on the four operational checks.

Two blind AI reviewers gave every note full credit. A later inspection found that none of Friday’s six notes explicitly timed a check after launch. One even specified a pre-launch check. The original ratings remain visible alongside this finding. Run `python3 -B tools/continuity.py --html shifts.html` to rebuild the bilingual reader from saved records. Evidence and participant notes remain in Chinese.
