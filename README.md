# AI PM 产品总监

**[Write a decision memo in English →](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html#own-title)** · [English case](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html) · [English guide](README.en.md)

**[打开四轮产品决策案例 →](https://shizhen-yi.github.io/shizhen-yi/ai-pm/)**　·　[试填一份模拟盲审表](https://shizhen-yi.github.io/shizhen-yi/ai-pm/grade.html)

会议里提到一个人的名字，AI 就能把任务派给他吗？[打开评审备忘录](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html#own-title)，点 **Try the meeting example**。先看[导出的样例](examples/meeting-memo.md)，再试两次。

1. 在 **Which role is accountable?** 填“待定”，点 **Build my memo**。系统保留这两个字，仍把负责人列为待确认。
2. 假设主持人已确认负责，改填“会议主持人”，重新生成。现在可以交给团队复核，工具不会写入 Jira。

回到[中文案例](https://shizhen-yi.github.io/shizhen-yi/ai-pm/)，先看“口头意愿”，再点“出现反例”。同一个 Jira 自动建单需求，哪条新证据会改变你的决定？无需安装 Skill。

> “会议结束后直接让 AI 写入 Jira，值得投入吗？”
>
> 先暂停无人确认的写入。六次合成记录里有四次人工补录，足以试一次只读草稿。随后两份反例显示，会中根本没有决定谁负责。此时该验证的，是能否在散会前确认未决事项。

[下载项目 ZIP](https://github.com/shizhen-yi/ai-pm-skill/archive/refs/heads/main.zip) · [四轮离线演示](examples/meeting-to-jira.html) · [阅读判断依据和反例](examples/meeting-to-jira.md) · [看 40 道题](evals/routing-cases.md) · [复测说明](evals/README.md)

这是面向中文产品经理和 AI 产品负责人的 Codex Skill 预览版。上面是人工编写的合成示例。**未实测模型自动触发、真实加载行为或产品收益。** 不连接 Jira，不代用户发信、批准上线或修改业务系统。

## 第二轮 · 外部模型结果与双人盲审

[离线评审表源码](examples/review-demo.html) · [四组导入格式和完整命令](evals/trial.md) · [冻结版本](evals/pilot.lock.json)

M3 保持首轮运行文件不变。这一轮增强评测流程。四组各 12 题，共 48 个情景、64 轮请求。M2 仅核验已知的本地指纹，包中不含变体内容。额外 6 题反例不改变已有分母。演练数据与真实模型、人工结果分开。

```sh
python3 -B pm.py trial demo ../practice
python3 -B pm.py trial init ../plan --seed repeat-01
python3 -B pm.py trial import ../plan ../unmeasured ../plan/result-template.json
python3 -B pm.py trial report ../unmeasured ../initial
```

上面最后两步使用未填写模板，预期 48 项未运行，正式计分为零。实际接入时给外部运行器使用 runner/jobs.json，按题、按轮提供输入。另存填写后的结果再导入新目录。绝不让被测模型接触答案或评审页面。原单组工具继续用于隔离测试和故障回归。

## 一分钟试用

下载后的项目目录里，直接用浏览器打开 `examples/meeting-to-jira.html`。选择各阶段即可切换材料，无需网络。网页预览平台不支持本地交互时可读同名 Markdown。

在本目录用 Python 3.9 或更新版本的标准库运行下列命令。它们不会发起模型调用。

```sh
python3 -B pm.py demo
python3 -B pm.py check
python3 -B -m unittest -v
```

- `demo` 用人工标注的事实演示 6 个场景。修改授权条件会改变规则判断。
- `check` 复算固定基准的 14 个文件、入口配置、章节、题库和 40 项结构化事实推演。候选中 21 个测试列为 P0。
- 单元测试只修改可丢弃的临时副本，覆盖缺件、答案泄漏、编号冲突、漏读、未知状态与恢复。验收详情见 [offline.json](evals/results/offline.json)。

## 在隔离环境试用 Skill

从项目目录执行。目标目录必须是项目外**尚不存在**的位置。工具只导出，不自动注册或修改宿主。

```sh
python3 -B pm.py pack ../pm-candidate
python3 -B pm.py pack ../pm-baseline --group M1
```

1. 检查 `../pm-candidate/ai-pm/`。运行包只有 SKILL.md、agents/openai.yaml 与八份参考。避免把评测答案或历史文件放入运行上下文。
2. 在单独的测试环境中，通过宿主的本地 Skill 目录加载这个 `ai-pm` 文件夹。若已有同名安装，保留原安装，另用隔离配置。不要在同一环境下同时注册两个版本。宿主发现和重新加载流程尚待实际验证。
3. 先点名，再在新上下文测试不点名的请求。只提供脱敏输入，不开放真实业务写权限。出现缺失参考、意外授权或版本不符，停止试用。移除测试环境中的候选挂载，重新选用原安装或基准导出文件夹。以前没有安装时只需退出测试环境。

| 要解决的事 | 可复制的提问 |
|---|---|
| 方向和取舍 | 使用 $ai-pm 比较三个需求。只有两个工程名额，哪些先不做？哪些证据会让你改判？ |
| 开发准入 | 评审收藏页 PRD 是否能进开发。只写了正常展示，未规定空列表和撤销。 |
| 上线 | Agent 向另一个系统建单超时，部分成功，部分状态未知。现在可以放量吗？ |
| 低风险微调 | 搜索按钮改叫查找，行为与权限不变。给研发一句范围和验收。 |
| 不该触发 | 只翻译“产品评审”四个字，不要展开。 |

## 怎么判断它有没有用

[盲测工具](evals/protocol.md) 分开检查发现、参考读取和产物质量。12 题小测保留 4 组、48 个运行位置。[首轮未测快照](evals/results/model-status.json) 全部未测。原入口关键词的简化匹配仅与 4/12 个触发标签一致。该数字只说明机械匹配不可靠，不代表旧模型效果。不能与已标注事实的 40 题规则测试计算提升比例。

**独立本机小测**　Qwen3-4B-Instruct-2507-4bit 在四种入口条件下回答同样的 12 道合成题，含多轮对话。首批每轮最多生成 512 个词元，38/48 个情景回答完整。对 10 个截断情景以 1,536 个词元上限从头补测后，共 47/48 个情景有完整答复。完整度只衡量有无截断。双人盲审未完成，暂不公布质量排名。在只要求修改按钮文字的题目中，候选曾声称改动已生效，缺少实际执行证据。输出仍需人工核对。

当前候选标识为 `0.1.0-rc.1-local`，基于 [f437fd24](https://github.com/shizhen-yi/ai-pm-skill/commit/f437fd24ab5714057f61b36cf67a9d875416a19c)。[改动和来源](PROVENANCE.md) 记录改动边界。未新增开源授权。
