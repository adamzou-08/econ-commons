# Pro 发版指南

## 更新打包清单

在 [pro/kit.json](../pro/kit.json) 的 `entries` 中为每份资料填写 `source`、`names.zh`、`names.en`、`language`、`course`、`purpose` 和 `status`。`source` 相对于 `pro/`，包内路径相对于解压出的课程文件夹。共用资料的 `course` 写 `common`。中英两版都用的资料将 `language` 写 `both`。

| 状态 | 本地预览 | 正式构建 |
| --- | --- | --- |
| `ready` | 打包 | 打包 |
| `draft` | 打包 | 跳过 |
| `gated` | 写入 `pending` | 写入 `pending` |

上表适用于 `0.x` 版本。当主版本为 `1` 或更高时（包括预发布版本），发布和预览构建都要求所有条目为 `ready`。构建失败时会列出每个未就绪条目的源路径、适用范围和状态。当前 `0.9.0` 将 `gated` 条目记录在 `pending`。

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

## 向网站提供 ZIP

仓库处于私有期间，网站直接托管并提供预构建 ZIP。把下列命令中的路径换成网站用于发布下载的静态目录。目录可在仓库外，也可与其他站点资源共用。

```sh
python3 scripts/build_pro.py --release --site-out "../site-static/pro"
```

命令将 `build/kits/` 中的四份发布 ZIP 和 `SHA256SUMS` 原样写入指定目录，并生成 `pro-downloads.json`。网站从清单的 `files[课程][语言]` 读取相对文件名 `name`、字节数 `size` 和校验值 `sha256`。部署清单时一起部署它所引用的 ZIP。

可用 `python3 scripts/verify.py --hub "../study-hub"` 核对已有的站点构建。检查会比对课程目录，从 `build/release.json` 查找四份 ZIP，再按各包内的 `manifest.json` 核对成员、字节数和 SHA-256。旧的浏览器现场打包检查已弃用。

## 打标签并发布

下载统一放在公开仓库 [econ-commons-packs](https://github.com/adamzou-08/econ-commons-packs/releases)：Pro 每个版本一个 Release（`pro-v<版本>`），旧版本移到 `pro-archive`，Lite 学习包都在固定标签 `lite` 里。本仓库的 Releases 只放 Max。

从包含已审核内容的提交打标签。推送后，GitHub Actions「Build Pro kits」会跑测试和隐私检查、构建并核对四份 ZIP，把它们存成构建产物 `pro-kits-pro-v<版本>`。

```sh
version="$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("pro/kit.json").read_bytes())["version"])')"
git tag -a "pro-v$version" -m "ECON Commons Pro $version"
git push origin "pro-v$version"
```

Actions 成功后，把产物发到下载仓库：

```sh
gh run download --repo adamzou-08/econ-commons --name "pro-kits-pro-v$version" --dir "build/pro-kits-$version"
gh release create "pro-v$version" --repo adamzou-08/econ-commons-packs --target main --latest \
  --title "Pro $version · 前置资料包 Starter kits" --notes-file <说明文件> "build/pro-kits-$version"/*
```

再做两件事：把上一版的四份 ZIP 上传到 `pro-archive`（`gh release upload pro-archive …`）后从旧版 Release 删除；把网站 `site.json` 的 `external_downloads.pro_base` 和文件名换成新版本，重新构建发布网站。

## 回滚

发布失败时，先在 Actions 查找失败步骤。上传中断且 GitHub 留下未发布草稿时，维护者可在 Releases 删除该草稿，保留标签，再重跑原工作流。

网站需要回滚时，部署上一版已验收的 ZIP、`SHA256SUMS` 和对应的 `pro-downloads.json`。已启用 Release 直链的网站可切回上一版的下载地址。首发没有可回退版本时，先停用该下载入口。需要从 GitHub 撤下资产时，由维护者处理对应 Release。保留原标签用于追溯，修正后更新 `kit.json` 的版本并推送新标签。

## 网站怎样提供下载（2026-11-23）

Claude Artifact 不托管 `.zip`。网站构建时（`sites/econ-study-hub/build.py`）会做三件事：

1. 把 `--site-out` 产出的每个 ZIP 解开。
2. 成员都是 `.md` / `.txt` / `.json`，逐个按 `manifest.json` 核对 SHA-256 后，作为网站文件发布。
3. 学生点下载时，页面按原来的文件夹结构重新打包，文件名与 Release ZIP 相同。

包内每个文件的字节，以及 `manifest.json`，都与 Release 完全一致；只是 ZIP 容器由浏览器生成。仓库公开后，学生可以直接从 GitHub Release 下载原 ZIP。
