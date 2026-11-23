# 备份你的课程工作区 / Back up your course workspace

**课程原件和个人笔记绝不能推到公开仓库。 / Never push original course materials or personal notes to a public repository.**

下文用 `local/my-course` 代表你的工作区。请换成自己的目录。Windows 上如果用 `py -3` 启动 Python 3，把下文的 `python3` 换成 `py -3`。 / Replace `local/my-course` with your workspace folder. On Windows, use `py -3` in place of `python3` if that is how you start Python 3.

## 1. 在电脑上存一份 ZIP / Save a ZIP on your computer

在 ECON Commons 仓库目录里运行。终端会显示备份位置和大小。 / Run this in the ECON Commons repository. The terminal shows where the backup is and how big it is.

```text
python3 -m tutormax backup "local/my-course"
```

默认位置是你的用户主目录下的 `EconCommonsBackups`。ZIP 文件名使用工作区目录名和 UTC 时间。它包含范围、课件、笔记、教案和审查报告。根目录下的 `.cache/`、`build/`、`dist/` 和各级 `__pycache__/` 会跳过。 / Backups go in `EconCommonsBackups` in your home folder by default. The ZIP name uses your workspace folder name and the UTC time. It includes your scope, course materials, notes, lessons and reviews, skipping `.cache/`, `build/` and `dist/` at the root and `__pycache__/` folders throughout.

如需把 `exports/` 里的课程包也存进去，加上 `--include-exports`。 / Add `--include-exports` to keep the lesson packages in `exports/` as well.

```text
python3 -m tutormax backup "local/my-course" --include-exports
```

用 `--list` 查看备份时间、大小和文件数。 / Use `--list` to see backup times, sizes and file counts.

```text
python3 -m tutormax backup --list
```

如果想换个位置，在备份和列表命令末尾都加 `--to "../course-backups"`。这个例子把 ZIP 存在 ECON Commons 仓库旁边的目录里。 / To choose another location, add `--to "../course-backups"` to both commands. This example saves ZIPs in a folder next to the ECON Commons repository.

### 从 ZIP 恢复 / Restore from a ZIP

把 `备份 ZIP 的路径` 换成要恢复的 ZIP。目标用新目录或空目录。 / Replace `备份 ZIP 的路径` with the path to your ZIP. Restore into a new or empty folder.

```text
python3 -m tutormax restore "备份 ZIP 的路径" "local/my-course-restored"
```

如果想恢复到已有目录，可以加 `--force`。原目录会改名为 `<目录名>.before-restore-<时间>`，保留在旁边。恢复后，终端会给出针对恢复目录的完整 `python3 -m tutormax doctor` 命令。 / To restore into a folder already in use, add `--force`. The original stays beside it under the name `<folder>.before-restore-<time>`. After restoring, the terminal prints the full `python3 -m tutormax doctor` command for your restored workspace.

## 2. 在 iCloud Drive 或 OneDrive 再存一份 / Keep a copy in iCloud Drive or OneDrive

1. 用 Finder 或文件资源管理器找到备份 ZIP，复制到自己的 iCloud Drive 或 OneDrive。 / Find the ZIP in Finder or File Explorer and copy it to your own iCloud Drive or OneDrive.
2. 等同步完成，确认在云盘里看得到这个 ZIP。 / Wait for sync to finish and check that the ZIP appears in your cloud drive.

**备份 ZIP 未加密，拿到文件的人就能打开。 / The backup ZIP is unencrypted. Anyone with the file can open it.** 使用云盘自带的账户登录和共享权限保护副本。把 ZIP 放在私人文件夹，关闭公开共享链接。 / Use your cloud drive’s sign-in and sharing controls. Store the ZIP in a private folder and keep public sharing links off.

## 3. 推到自己的私有 GitHub 仓库 / Push to your own private GitHub repository

下面的命令可以交给 Claude Code 或 Codex 逐条运行。先告诉它你核对过的仓库地址和要上传的 ZIP 文件名。 / You can ask Claude Code or Codex to run these commands one at a time. Give it the repository URL you verified and the ZIP filename to upload.

1. 用自己的 GitHub 账号新建一个仓库，选择 **Private**。打开新仓库页面，确认名称旁显示 **Private**，再复制它的 HTTPS clone URL。 / Create a repository from your own GitHub account and select **Private**. Open its page, confirm it shows **Private**, and copy its HTTPS clone URL.

2. 把 URL 填到第一个引号里，从 ECON Commons 目录运行下列命令。这会把私有仓库下载到旁边一个单独的目录。 / Put the URL in the first set of quotes and run this from ECON Commons. It clones the private repository into a separate folder next to it.

   ```text
   git clone "你的私有仓库 HTTPS 地址" "../my-course-private"
   ```

3. 用 Finder 或文件资源管理器把 ZIP 复制到 `my-course-private`。让 AI 核对 `origin` 的 fetch 和 push 地址都是刚才确认的私有仓库。 / Copy the ZIP into `my-course-private` in Finder or File Explorer. Ask the AI to check that both the fetch and push URLs for `origin` match the private repository you verified.

   ```text
   git -C "../my-course-private" remote -v
   ```

4. 把引号里的文件名换成实际 ZIP 文件名，只添加这一份。 / Replace the filename in quotes with your ZIP filename and stage just that file.

   ```text
   git -C "../my-course-private" add -- "你的备份文件名.zip"
   ```

5. 确认下面的命令只列出这个 ZIP，再进行下一步。 / Confirm that this command lists only your ZIP before continuing.

   ```text
   git -C "../my-course-private" diff --cached --name-only
   ```

6. 保存这次备份记录。 / Commit the backup.

   ```text
   git -C "../my-course-private" commit -m "Back up my course workspace"
   ```

7. 推送到私有仓库，回到 GitHub 页面确认能看到 ZIP，且仓库仍显示 **Private**。 / Push to the private repository. On GitHub, check that the ZIP is there and the repository still shows **Private**.

   ```text
   git -C "../my-course-private" push -u origin HEAD
   ```

如需恢复，下载 ZIP 后按本页的恢复步骤操作。若 GitHub 因 ZIP 太大而拒绝上传，可以用上面的云盘方式。 / To restore, download the ZIP and follow the restore steps on this page. If GitHub rejects the ZIP because of its size, use the cloud-drive method above.
