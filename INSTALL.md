# Project-local install / 项目内安装

This helper puts the selected and verified `ai-pm` runtime under one project
directory at `.agents/skills/ai-pm`. It reads the runtime from this repository
only. It does not accept a package path or edit global Codex settings, package
managers, or another project.

这个工具只把本仓库选定并经过校验的 `ai-pm` 运行包放进一个项目的
`.agents/skills/ai-pm`。它不接受外部运行包路径，也不会修改全局 Codex 配置、
包管理器或其他项目。

To test a decision without installing anything, use the [offline comparison](docs/review.md).
If a generic Skill manager has already placed files at the destination, use a
separate project for this installer. It cannot manage or remove those copies.

只想试跑一次，可以直接[离线复核](docs/review.md)。如果已用通用 Skill
管理器复制过文件，请另选空项目试装。这个安装器不会接管或删除其他工具复制的文件。

## Check and pack / 检查与导出

Use Python 3.9+ at the repository root.

```sh
python3 -B pm.py check
python3 -B pm.py pack ../ai-pm-export --group M4
```

The existing pack command remains available for evaluation exports. The
installer does not consume that directory. It performs its own integrity check
and reads the selected runtime directly from this repository.

`pack` 仍可用于评测导出，但安装器不会读取这个目录。安装器自己执行完整性
检查，只从本仓库读取选定的运行包。

## M6 workflow / 项目决策工具

M6 adds three Python scripts and a workflow reference. It is opt-in. The default M4 runtime still has ten files. Use a new project path or a clean test folder.

```sh
git init -q ../pm-workflow
python3 -B tools/install.py install ../pm-workflow --group M6
python3 -B tools/install.py status ../pm-workflow
cd ../pm-workflow
python3 -I -B .agents/skills/ai-pm/scripts/journal.py list
python3 -I -B .agents/skills/ai-pm/scripts/calc.py savings --baseline 3690 --fixed-cost 1230 --per-unit 9.50 --target 950
```

The first command in the project lists existing topics without creating a history. The second shows a ceiling of 158 reviews. [Try a conversation, run the checks, and resume from disk](references/workflow.md). Run `python3 -B tools/install.py uninstall ../pm-workflow` from the repository to remove the installed Skill. This leaves project decisions intact.

M6 是可选的 14 文件运行包。先阅读[入口](evals/history/m6/SKILL.md.txt)和[操作示例](references/workflow.md)。在目标项目中重新打开 Codex，点名 `$ai-pm`。不装 Skill 也可直接从仓库运行 `scripts/` 下的工具。项目目录是记录的边界，切换项目请切换工作目录。

Saving is explicit. `journal.py save` stores plaintext under the current directory's `.ai-pm/` and uses a hard link to publish each new revision. Use a local filesystem with hard link support. Keep secrets out. The ignore file does not prevent sharing through backups, cloud sync or forced Git adds.

只有要求保存时才写入决定。主题名使用小写英文字母或数字开头，后面可带短横线和下划线，最长 48 个字符。例如 `catalog-pilot`。中文标题放在内容里。`.ai-pm/` 明文保存在项目内，需要文件系统支持硬链接。工具不会同步记录。卸载保留这些文件。

## Earlier experiments / 较早的实验版

The default is M4. To try the shorter M5.1 in a separate, empty test project, run these commands from the repository root. Choose a fresh directory name. Use `--group M5` instead to reproduce the candidate from the [three-way study](evals/triad/README.md). The [M5](evals/history/m5/SKILL.md.txt) and [M5.1](evals/history/m5.1/SKILL.md.txt) entries are experimental.

默认安装 M4。下面在新的空项目中试用精简版 M5.1，最后一条用于撤回。原三组盲测用 `--group M5`。切换版本不会覆盖已装文件。`status` 和 `uninstall` 会校验清单并识别版本。

```sh
git init -q ../ai-pm-experiment
python3 -B tools/install.py install ../ai-pm-experiment --group M5.1
python3 -B tools/install.py status ../ai-pm-experiment
python3 -B tools/install.py uninstall ../ai-pm-experiment
```

## Install / 安装

```sh
python3 -B tools/install.py install /path/to/project
```

The project must already be a real directory. The `.agents/skills/ai-pm`
directory is created when absent. An existing directory without this tool's
manifest, a changed file, an empty pre-existing target, or a symlink in any
path component stops the command without overwriting anything. Running the
same command again is safe when every recorded file is unchanged.

On macOS only, the installer accepts the system aliases `/tmp` and `/var` after
checking that they lead directly to `/private/tmp` and `/private/var`.
It still checks the remaining path for links. A relative sibling project
such as `../pm-workflow` is supported.

目标项目必须已经存在且不是符号链接。缺少 `.agents/skills/ai-pm` 时会创建。
如果目标已有同名目录但没有本工具清单、文件被改过、已有空目录或任一路径段
出现符号链接，命令会停止，不覆盖任何内容。文件未变化时可重复执行。

macOS 上会先核实 `/tmp` 和 `/var` 分别指向系统的 `/private/tmp` 和
`/private/var`。仍会检查其余路径中的符号链接，支持 `../pm-workflow` 这样的同级目录。

查看状态：

```sh
python3 -B tools/install.py status /path/to/project
```

## Remove / 撤回

```sh
python3 -B tools/install.py uninstall /path/to/project
```

Removal checks every fixed runtime file and the version manifest first. If a
user changed an installed file, the command refuses to remove the package.
Unrelated files in `.agents/skills/ai-pm` are preserved. Only empty directories
created by this installer are removed.

撤回前会检查当前固定运行文件和版本清单的哈希。如果用户改过其中任何文件，
命令会拒绝删除。目录内与本工具无关的文件会保留，只有本工具创建且现在为空
的目录才会移除。

Keep the same checkout for removal. Before switching versions, uninstall with the original checkout, then install from the new checkout. If a file has changed, save your edits and review the difference before restoring any file.

撤回请用安装时的同一版仓库。换版先用原版撤回，再安装新版。若有个人修改，先另存并核对差异。
