# Pro 发版指南

## 更新打包清单

在 [pro/kit.json](../pro/kit.json) 的 `entries` 中为每份资料填写 `source`、`names.zh`、`names.en`、`language`、`course`、`purpose` 和 `status`。`source` 相对于 `pro/`，包内路径相对于解压出的课程文件夹。共用资料的 `course` 写 `common`。中英两版都用的资料将 `language` 写 `both`。

| 状态 | 本地预览 | 正式构建 |
| --- | --- | --- |
| `ready` | 打包 | 打包 |
| `draft` | 打包 | 跳过 |
| `gated` | 写入 `pending` | 写入 `pending` |

`ready` 和 `draft` 的源文件都应存在。`gated` 可先登记计划路径，内容闸门和转为 `ready` 的时间由维护者决定。Markdown 里的相对链接按当前课程和语言 ZIP 中的文件名解析。改名或调整状态时，一起检查引用该文件的文档。

两个语言的 README、项目指令和主题导航是生成项。它们以 `kit.json` 为输入，分别使用 `readme`、`instructions` 和 `topics` 生成器。带 `site` 字段的条目也会写到站点目录片段。修改 `courses` 的导航资料后，从仓库根目录更新派生的 `pro/catalogue.json`。

```sh
python3 scripts/build_pro.py --write-catalogue
```

## 本地预览和验收

```sh
python3 scripts/build_pro.py --preview
```

打开 `build/preview/kits/` 下的 ZIP。每个 ZIP 的课程文件夹内有一份本语言的 README 和 `manifest.json`。`files` 记录每个资料文件的 SHA-256 和字节数，`pending` 记录这门课和语言适用的待补资料。发布 ZIP 和校验文件默认生成在 `build/kits/`，可用 `--out` 指定其他输出目录。

```sh
python3 -m unittest discover -s tests -v
python3 scripts/privacy_check.py
python3 scripts/build_pro.py --release
(cd build/kits && shasum -a 256 -c SHA256SUMS)
```

构建使用固定的成员顺序及 UTC 时间。未设置 `SOURCE_DATE_EPOCH` 时采用 2020-01-01 00:00:00。设定时使用整数 Unix 秒，早于 1980-01-01 的值取 ZIP 可表示的最早日期，奇数秒向下取整。

## 打标签并发布

从包含已审核内容的发布提交执行以下命令。版本值取自 `pro/kit.json`。推送标签后，GitHub Actions 核对标签和版本，并上传校验过的四份 ZIP 及 `SHA256SUMS`。

```sh
version="$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("pro/kit.json").read_bytes())["version"])')"
git tag -a "pro-v$version" -m "ECON Commons Pro $version"
git push origin "pro-v$version"
```

在 Actions 中确认 `Release Pro` 执行成功，再去该标签的 Release 检查五份资产。网站接入时，可根据 `build/release.json` 的 `tag` 和 `kits[].path` 的文件名，生成 `<仓库 URL>/releases/download/<tag>/<文件名>` 下载地址。

## 回滚

发布失败时，先在 Actions 查找失败步骤。上传中断且 GitHub 留下未发布草稿时，维护者可在 Releases 删除该草稿，保留标签，再重跑原工作流。

已发布版本需要回滚时，把站点下载地址切回上一份已验收的 Release。首发没有可回退版本时，先停用该下载入口。需要从 GitHub 撤下资产时，由维护者处理对应 Release。保留原标签用于追溯，修正后更新 `kit.json` 的版本并推送新标签。
