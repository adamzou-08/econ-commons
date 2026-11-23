# 在 macOS 安装 Max

在应用程序里打开 **Terminal（终端）**。每次复制一条命令，按 Return 执行。

## 1. 安装 Git 和 Python

打开 Apple 的命令行工具安装窗口。完成后应看到安装成功提示。如果终端提示 Command Line Tools 已经安装，可以直接检查版本。

```sh
xcode-select --install
```

检查 Git。预期看到 `git version` 和版本号。

```sh
git --version
```

检查 Python。预期看到 `Python 3.9` 或更高的版本号。

```sh
python3 --version
```

如果找不到 `python3` 或版本低于 3.9，打开 Python 的 macOS 下载页。下载并运行页面上对应的 `.pkg` 安装程序，重新打开 Terminal，再检查一次版本。`TODO(verify)` 下载页上的安装选项待核对。

```sh
open https://www.python.org/downloads/macos/
```

## 2. 安装 Claude Code 或 Codex

任选一条。Claude Code 安装结束应看到完成提示。`TODO(verify)` Claude Code 的 macOS 安装命令待核对。

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

Codex 安装结束应看到完成提示。`TODO(verify)` 本机 CLI 含有这个脚本地址，首次安装命令待核对。

```sh
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

## 3. 下载仓库

推荐用 git 下载，以后可以直接更新。在 Terminal 运行下面的命令，预期看到 `Cloning into 'econ-commons'`。如果 GitHub 要求登录，用已经获得仓库访问权限的账户。

```sh
git clone https://github.com/adamzou-08/econ-commons.git
```

不想用 git 也可以：在仓库的 GitHub 页面点 **Code → Download ZIP**，解压后把文件夹改名为 `econ-commons`，再在 Terminal 里进入这个文件夹。这样下载的仓库不能用命令更新，以后要重新下载。doctor 会给出一条黄色提示，这是正常的。

## 4. 打开工具并信任文件夹

进入项目目录。成功时通常没有文字输出。

```sh
cd econ-commons
```

启动你安装的 CLI。第一次打开时，先按提示登录，再确认当前目录是刚下载的 `econ-commons`，然后选择信任这个文件夹。

- **Codex**：第一次还会询问是否启用本项目的 hooks。请选择启用，它们只做两件事：开工时提示进度；提交前检查你有没有把课件放进仓库。
- **Claude Code**：信任文件夹后，hooks 会自动生效。

```sh
claude
```

```sh
codex
```

## 5. 检查 Max

在项目目录的终端运行 `doctor`，或把这条命令交给刚打开的 AI 执行。必需项通过时显示 ✓。标有 ✗ 的项目旁会写修复办法，标有 – 的项目可选。

```sh
python3 -m tutormax doctor
```

## 6. 对 AI 说第一句话

在 Claude Code 或 Codex 的输入框里输入「开始 Max」。AI 会带你一步步完成：检查环境，选路线（用现成的 ECON0010 / ECON0005 方案，或者自己的课），把课件拖进它打开的文件夹，确认范围，备课和双审，然后上课。

下次打开时，说「继续」就能接着上次的进度。
