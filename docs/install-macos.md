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

在 Terminal 运行 clone 命令。预期看到 `Cloning into 'econ-commons'`。如果 GitHub 要求登录，使用已获仓库访问权限的账户。

```sh
git clone https://github.com/adamzou-08/econ-commons.git
```

## 4. 打开工具并信任文件夹

进入项目目录。成功时通常没有文字输出。

```sh
cd econ-commons
```

启动你安装的 CLI。第一次打开时按提示登录，确认当前目录是刚才 clone 的 `econ-commons` 后信任这个文件夹。若出现项目 hooks 审批，核对来源后启用它们。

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

在 Claude Code 或 Codex 的输入框说「用 Max 为我的课建工作区」。AI 会询问课程名称、授课语言和你这次想解决的问题。
