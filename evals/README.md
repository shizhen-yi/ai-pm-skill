# 评测工具

[五日连续交班模拟](continuity/README.md)跟踪同一张器材预约单。查看每天的增量、命中的变更、沿用依据、首交错漏与实际退回次数。用 `python3 -B tools/continuity.py` 复算。

[项目决策工作流对照](workflow/README.md)用同一模型做两轮需求追问、决策计算、三份文档审查和跨会话恢复。两组均有本地工具。`python3 -B tools/workflow.py` 复算，`--case 07` 查看实际磁盘变化。

[三组盲测和短任务补测](triad/README.md)可按题查看评语与原始回答。`python3 -B tools/triad.py` 复算新题主测，`--brief` 复算 M5.1 的六道新题，`--diagnostic` 单独核对看过题后的篇幅。三批分开报告。

[同模型匿名对照与单独补测](paired/README.md)包含 18 道新题的完整输入、72 份回答、逐项评分和离线复算命令，独立于下面的历史评测。

默认 `pack` 和 `prepare` 使用 M4。查看[本版实际试跑](../examples/field-test/README.md)。历史四组对照仍冻结在 M0–M3。有关导入与复核，请读 [四组外部结果导入与盲审](trial.md)。下文是首轮单组工具，不能替代独立双人评审。M2 可用新工具外部导入，仍不提供原文件。

在项目根目录运行。Python 3.9+，无第三方依赖、无自动联网、无模型调用。先读 [操作协议](protocol.md) 和 [通过条件](acceptance.md)。[题目与判据索引](routing-cases.md) 只供操作者使用。

```sh
python3 -B pm.py check
python3 -B pm.py check --json
python3 -B -m unittest -v
python3 -B pm.py prepare ../pm-pilot
python3 -B pm.py score ../pm-pilot/operator.json
```

最后一条命令在未填写时会报告 12 个 NOT_RUN 并返回 2，防止把缺测误认为通过。再次导出请选择新的输出目录。评分时保持原始 participant 不变，不要把回答写入题签目录。

| 需要什么 | 命令或文件 |
|---|---|
| 12 题原始基准自然模式 | `python3 -B pm.py prepare ../pm-current --group M1` |
| 无 Skill 对照 | `python3 -B pm.py prepare ../pm-default --group M0` |
| 候选 40 题自然模式 | `python3 -B pm.py prepare ../pm-all --suite full` |
| 候选 31 题点名模式 | `python3 -B pm.py prepare ../pm-explicit --suite full --mode explicit` |
| 40 个输入 | inputs 仅含按顺序排列的 turns。题号来自文件名，导出后随机替换为 Q 编号 |
| 40 份判据 | expected 独立保存触发、风险、路线、优先级、章节、必需内容、禁止内容及故障条件 |
| 锁定数据 | freeze.json 校验 83 份文件，含输入、判据、抽题表、验收要求和人工事实 |
| 可复算的静态结果 | results/offline.json 和 results/literal-control.json |
| 尚未运行的模型记录 | results/model-status.json。每组 12 项，答案和轨迹均为空，同步保留缺测原因 |

**读数限制。** checks/core.py 只接受本项目约定的单行 YAML 子集，额外键和多行标量需要先扩展解析器。只读参考标题时忽略代码围栏。checks/policy.py 使用 fixtures/facts.json 的人工标签，独立于文字输入进行确定性计算。对照的只是最高风险、主路线序列和必读模块集合。它不模拟自然语言理解，也不验证具体回答、真实引用或章节消费。literal-control 的词表来自基准 description 的触发短语，按并列词拆分、大小写折叠后匹配首轮文本。两种读数的输入条件和分母不同。

**历史隔离。** history 保存原题与旧标准，不随运行包导出。M2 没有授权的可分发版本，工具拒绝生成该组。M0 不带任何运行文件，M1、M3、M4 及实验版 M5、M5.1、M6 需分别安装和测试。不要把本项目整个目录作为被测模型工作区。
