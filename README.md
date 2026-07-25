# AI PM 产品总监 Skill

一个面向 Codex 的高级产品决策 Skill。它先判断方向是否值得投入，再将通过的方向转化为可验证、可执行、可上线的产品方案。

## 能力

- 产品方向、商业模式与需求真实性判断
- 产品组合、优先级与资源取舍
- MVP、PRD 与需求评审
- AI / Agent 产品生产就绪评估
- 交付、上线 Go / No-Go 与产品复盘
- 基于证据级别、置信度、反证和推翻条件输出结论

## 安装

```bash
git clone https://github.com/shizhen-yi/ai-pm-skill.git ~/.codex/skills/ai-pm
```

安装后重新启动 Codex，或开启一个新会话，让 Skill 被重新发现。

## 使用

在提示词中直接点名 Skill：

```text
使用 $ai-pm 评审这个 AI 产品方向是否值得投入。
```

也可以使用自然语言触发，例如：

```text
从产品总监视角严苛评审这份 PRD。
判断这个 Agent 产品能不能上线，并给出 Go / No-Go 结论。
三个项目只能保一个，请给出资源取舍建议。
```

## 目录

```text
ai-pm/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── evals/
└── references/
```

`SKILL.md` 保存核心路由与决策规则；详细方法、交付检查、模板和评测用例按需放在 `references/` 与 `evals/`。
