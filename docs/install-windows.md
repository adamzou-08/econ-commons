# 在 Windows 安装 Max

从桌面左下角的 Start 菜单打开 **PowerShell**。每次复制一条命令，按 Enter 执行。

## 1. 安装 Git 和 Python

用 Windows Package Manager 安装 Git。完成后应看到 `Successfully installed`。`TODO(verify)` Windows 安装包 ID 待核对。

```powershell
winget install --id Git.Git -e
```

安装 Python 3.13。完成后应看到 `Successfully installed`。`TODO(verify)` Windows 安装包 ID 和 Python Launcher 安装状态待核对。

```powershell
winget install --id Python.Python.3.13 -e
```

重新打开 PowerShell 后检查 Python。预期看到 `Python 3.9` 或更高版本。

```powershell
py -3 --version
```

## 2. 安装 Claude Code 或 Codex

任选一条。Claude Code 安装结束应看到完成提示。`TODO(verify)` Claude Code 的 Windows 安装命令待核对。

```powershell
irm https://claude.ai/install.ps1 | iex
```

Codex 安装结束应看到完成提示。`TODO(verify)` 本机 CLI 含有这个脚本地址，Windows 首次安装待实测。

```powershell
irm https://chatgpt.com/codex/install.ps1 | iex
```

## 3. 下载仓库

从 Start 菜单打开 **Git Bash**，它随 Git for Windows 安装。在 Git Bash 运行 clone 命令，预期看到 `Cloning into 'econ-commons'`。如果 GitHub 要求登录，使用已获仓库访问权限的账户。

```sh
git clone https://github.com/adamzou-08/econ-commons.git
```

## 4. 打开工具并信任文件夹

在 Git Bash 进入项目目录。成功时通常没有文字输出。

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

在项目目录的 Git Bash 运行 `doctor`，或把这条命令交给刚打开的 AI 执行。必需项通过时显示 ✓。标有 ✗ 的项目旁会写修复办法，标有 – 的项目可选。

```sh
py -3 -X utf8 -m tutormax doctor
```

## 6. 对 AI 说第一句话

在 Claude Code 或 Codex 的输入框说「用 Max 为我的课建工作区」。AI 会询问课程名称、授课语言和你这次想解决的问题。
