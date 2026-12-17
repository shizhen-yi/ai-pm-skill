# Project-local install / 项目内安装

This helper puts the selected and verified `ai-pm` runtime under one project
directory at `.agents/skills/ai-pm`. It reads the runtime from this repository
only. It does not accept a package path or edit global Codex settings, package
managers, or another project.

这个工具只把本仓库选定并经过校验的 `ai-pm` 运行包放进一个项目的
`.agents/skills/ai-pm`。它不接受外部运行包路径，也不会修改全局 Codex 配置、
包管理器或其他项目。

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

## Optional experiments / 可选实验版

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

目标项目必须已经存在且不是符号链接。缺少 `.agents/skills/ai-pm` 时会创建。
如果目标已有同名目录但没有本工具清单、文件被改过、已有空目录或任一路径段
出现符号链接，命令会停止，不覆盖任何内容。文件未变化时重复执行是幂等的。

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
