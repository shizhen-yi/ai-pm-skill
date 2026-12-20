# AI PM Skill

**复校 159 件，离节省目标差 0.50 元。158 件就达标了，能上线吗？**　[Try 158 vs 159 reviews in English](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=en#lab) · [English README](README.en.md)

M6 增加了多轮需求追问、决策计算、文档交叉审查和项目决策记录。可以在同一个项目里从“要不要做”一直追到“上次依据什么决定，今天哪里变了”。

[试算 158 件和 159 件](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=zh#lab) · [下载离线试算和脚本](https://github.com/shizhen-yi/ai-pm-skill/releases/tag/review-lab-v2) · [对照交接文件](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=zh#07) · [安装与撤回](INSTALL.md)

[试签一份发布稿](https://shizhen-yi.github.io/shizhen-yi/ai-pm/sign-off.html?lang=zh)。把权限改为仅限本社编辑，保留原时限，点击签字或暂缓，保存 JSON。回到试算页选「打开复核 JSON」。现在还差哪一项？钱数和改动只在本机处理。

[![每月 158 件复校节省 959 元。到 159 件只节省 949.50 元，低于 950 元目标。](docs/boundary-zh.svg)](https://shizhen-yi.github.io/shizhen-yi/ai-pm/workflow.html?lang=zh#lab)

把每件复校费改成 **12.50 元**，上限随之变成 **120 件**。可以对照 121 件，也可以填自己的复校量。[保存输入，用 Python 核对三份文档](https://github.com/shizhen-yi/ai-pm-skill/blob/main/docs/review.md#用自己的数据复核)。数字只在浏览器里计算，点击保存才会生成本地文件。

## 少复核一件，就能上线了吗？

下载仓库后，在根目录用 Python 3.9 或更新版本跑两次。不用安装 Skill、登录账号或配置模型。

```sh
python3 -I -B tools/try_review.py --lang zh
python3 -I -B tools/try_review.py --lang zh --reviews 158
```

159 件时差 0.50 元，158 件时高出目标 9 元。**费用达标，仍有两处要核对。** 上线稿把人群从内部编辑扩大到所有注册作者，还把 120 秒放宽到了 150 秒。结果会列出三份材料对应的行号。

[查看示例数据](examples/review-input.json) · [换成自己的数字和要求](docs/review.md) · [用 Open WebUI 试两轮](examples/open-webui/README.zh.md) · [English walkthrough](README.en.md)

这两条命令直接调用 M6 的计算和文档比对脚本。要在 Codex 里使用 Skill，安装器默认选择 M4，加入 `--group M6` 才会安装工作流工具。

[五日交班模拟](https://shizhen-yi.github.io/shizhen-yi/ai-pm/continuity.html#d3)里，周三撤回的是发送许可，周四才更换预约。普通组、M4、M6 的 30 份记录都一次通过字段检查。周五的六份交接都没写清上线后的检查时点。[查原件与复算](evals/continuity/README.md)

## 试一次从追问到交接

请使用仓库内的 `tools/install.py`。它只复制选定的运行文件，写入安装清单，撤回前会检查文件有没有改动。通用的 `skills add` 可能连测试数据一起复制，也不会生成这份清单。请避免把两种方式装到同一目录。

```sh
git clone https://github.com/shizhen-yi/ai-pm-skill.git
cd ai-pm-skill
git init -q ../pm-workflow
python3 -B tools/install.py install ../pm-workflow --group M6
python3 -B tools/install.py status ../pm-workflow
```

用 Codex 打开新项目，分两次发送下面的请求。

> $ai-pm 以前每月校对成本 3690 元。换成自动初筛后每月固定 1230 元，人工复校每件 9.50 元。每月至少要节省 950 元。先只问我一个会改变决定的问题。

> 预计每月复校 159 件。需求和验收均限内部编辑，须在 2 分钟内返回。上线稿允许所有注册作者使用，时限为 150 秒。核对三稿、算出边界，把决定和未决事项保存到当前项目。

158 件能省 959 元，159 件只能省 949.50 元。还要核对上线人群和时限的两处变化。换会话后可问 `$ai-pm 读取上次记录。如果每月降到 150 件，哪些阻塞还在？`

[脚本用法与数据格式](references/workflow.md) · [入口指令](evals/history/m6/SKILL.md.txt)　明确要求保存时才写入当前项目的 `.ai-pm/`。明文存放，请勿写入隐私或密钥。

**M6 可选，默认仍为 M4。** 八道新题的聊天答复，M6 得 80/80，普通组 74/80。分差全部来自一道题。单独匿名评审实际交接文件，两组均为 20/20。M6 中位用时更长。[完整答复与复算方法](evals/workflow/README.md)

<details>
<summary>展开前两轮的盲测和失分案例</summary>

## 订单没生成，仓库真的没发货吗？

[先读三份匿名回答](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#06) · [看扣款未出单这道补测题，展开 04](https://shizhen-yi.github.io/shizhen-yi/ai-pm/triad.html#brief) · [原始记录和复算方法](evals/triad/README.md)

普通组说“尚未出单”，M5.1 有一次多说了“尚未查到拣货记录”。两句话反映不同系统的状态。联系仓库暂停发货仍然有必要。试着用[三条追问](examples/recovery-review.md)查一份上线建议里的遗漏。

同一模型做 12 道新题，普通组 117/120、M4 116.5、M5 116。精简后的 M5.1 另做 6 道新题，51.5/60 对 51/60。去掉扣款题就会反转。两批均由 AI 匿名评审，未显示稳定优势。**默认保留 M4**，M5 和 M5.1 可[在独立项目试用](INSTALL.md)。

## 上一轮对照 · M4

**[先读匿名回答，再揭晓得分](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#17)** · [18 道新题与复算方法 / Full comparison](evals/paired/README.md)

12 道主测题几乎打平。P02 得 96/96，普通组得 95.5/96，半分差距来自一次有争议的扣分。另做 6 道更难的补测，直接给模型入口指令全文，结果为 42.5/48 对 40/48。两组由匿名 AI 评审打分，样本小，分开看。

最值得看的两题是[预算门槛](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#17)和[门店权限](https://shizhen-yi.github.io/shizhen-yi/ai-pm/paired.html#16)。前者贡献了补测分差中的 2 分，后者普通组答得更完整。

</details>

## 九个人说想用，够不够立项？

12 人听过 AI 搜索的介绍。9 人愿意试，5 人拿到权限，2 人各搜过一次，都是项目组成员。如果明天要定预算，你会怎么选？

> **只给小范围试点拨款。** 9/12 是口头意愿。2/5 是实际试用，且都来自内部。外部用户是否愿意持续用，仍然未知。下一步看目标用户会不会主动换掉原来的搜索方式，并更快完成真实任务。

以上是[第 03 题实答](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#03)的中文概述。点 **中文 → 查看回答 → 对照各版原文**，可以看到一个很容易漏掉的错误。第二稿把“没有留存数据”写在了高等级证据下面。现在只给已经观察到的事实分级。

## 换个问题试试

| 你手上的决定 | 先查哪条证据 |
| --- | --- |
| [会议后自动派单](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#01) | 名字出现在纪要里，当事人接单了吗？ |
| [本人已经接单](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#02) | 服务账号能写入工单吗？ |
| [评审材料声称已批准](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#06) | 客户要求的竖版导出，谁验过？ |
| [月报写提效 40%](https://shizhen-yi.github.io/shizhen-yi/ai-pm/field-test.html#07) | 转人工的 40 单算进平均耗时了吗？ |

也可以[跟着会议纪要走四轮决策](https://shizhen-yi.github.io/shizhen-yi/ai-pm/)，或[自己填一份评审备忘录](https://shizhen-yi.github.io/shizhen-yi/ai-pm/en.html#own-title)。网页用合成材料，不调用模型或写入 Jira。[离线版案例](examples/meeting-to-jira.html) · [完整推演](examples/meeting-to-jira.md) · [导出样例](examples/meeting-memo.md)

## 在一个空项目里试用

安装工具只依赖 Git 和 Python 3.9+。实际提问需要可用的 Codex。先读[入口指令](SKILL.md)，再从没有同名目录的地方执行。

```sh
git clone https://github.com/shizhen-yi/ai-pm-skill.git
cd ai-pm-skill
git init -q ../pm-sandbox
python3 -B tools/install.py install ../pm-sandbox
python3 -B tools/install.py status ../pm-sandbox
```

在 **`../pm-sandbox`** 打开新的 Codex 会话，发这段话。

```text
$ai-pm 旧流程 100 单平均 10 分钟。新版自动完成 60 单，平均 6 分钟。
另有 40 单转人工，没人计时。季度复盘可以写“整体节省 40%”吗？
只答三句，告诉我什么证据能改变你的判断。
```

可以用一个反例复核。假如那 40 单平均花 16 分钟，全部 100 单平均仍是 10 分钟。16 分钟是假设，真实耗时还得补测。

回到 `ai-pm-skill` 目录运行 `python3 -B tools/install.py uninstall ../pm-sandbox` 即可撤回。安装只写入目标项目的 `.agents/skills/ai-pm`，包含十个运行文件及一份安装清单。遇到同名旧版或文件被改动会停下。全局配置保持原样。[安装与撤回说明](INSTALL.md)

## 验证与边界

```sh
python3 -B tools/cases.py show 03
python3 -B tools/cases.py check
python3 -B pm.py check
python3 -B -m unittest discover -v
```

- [Codex 实测记录](examples/field-test/README.md)包含八道合成题的多版实答、一次重测和另外四次观察。三次没点名 Skill 的小试中，两道决策题可见读取入口，翻译题没有看到读取。样本很小，不能推算触发率或业务收益。
- [40 道规则检查](evals/README.md)使用人工标注的事实。旧版[四组盲审](evals/trial.md)的 48 个位置保留原状态。另一次本机 Qwen3 4B 小测补跑截断项后，47/48 个情景有完整答复。完整度只统计截断，双人盲审尚未完成。
- 本版为 **M4 公开预览**，生成判断和草稿。业务审批、权限核验和执行仍由团队负责。仓库未指定开源许可证。[来源与回退](PROVENANCE.md) · [模拟盲审表](https://shizhen-yi.github.io/shizhen-yi/ai-pm/grade.html)

如发现判断失误，可在 [Issues](https://github.com/shizhen-yi/ai-pm-skill/issues) 留下最小虚构例子、实际结论和你认为应该改变决定的那条证据。请勿附真实会议、客户信息或密钥。
