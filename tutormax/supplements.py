"""Register public course material (links only) that the learner chose as a supplement."""
import json
import re
from datetime import datetime, timezone

from .course import demand, read_course
from .portable import json_bytes, local_path, write_atomic

FILE = "supplements.json"


def load(home):
    read_course(home)
    path = local_path(home, FILE)
    if not path.exists():
        return path, dict(schema=1, items=[])
    try:
        data = json.loads(path.read_bytes())
    except (ValueError, RecursionError) as error:
        raise ValueError("supplements.json 不是有效的 JSON，没有改动它。 / supplements.json is not valid JSON; it was left unchanged.") from error
    demand(isinstance(data, dict) and data.get("schema") == 1 and isinstance(data.get("items"), list),
           "请检查 supplements.json 的格式。 / Check the format of supplements.json.")
    return path, data


def short(value, field, limit):
    demand(value is None or isinstance(value, str) and value.strip() and len(value) <= limit and "\n" not in value,
           f"{field} 请写一行，最多 {limit} 字。 / Use one line of up to {limit} characters for {field}.")
    return value.strip() if value else None


def add(home, title, url, license=None, note=None):
    path, data = load(home)
    title = short(title, "title", 200)
    demand(title, "请写标题。 / Give a title.")
    demand(isinstance(url, str) and len(url) <= 500 and re.fullmatch(r"https://[^\s]+", url),
           "只登记 https:// 开头的链接。 / Only https:// links can be registered.")
    if any(item.get("url") == url for item in data["items"]):
        return None
    used = {item.get("id") for item in data["items"]}
    number = 1
    while f"W{number}" in used:
        number += 1
    item = dict(id=f"W{number}", title=title, url=url, license=short(license, "license", 120),
                note=short(note, "note", 300), added=datetime.now(timezone.utc).date().isoformat())
    data["items"].append(item)
    write_atomic(path, json_bytes(data))
    return item


def remove(home, item_id):
    path, data = load(home)
    kept = [item for item in data["items"] if item.get("id") != item_id]
    demand(len(kept) < len(data["items"]), f"找不到 {item_id}。 / {item_id} is not registered.")
    data["items"] = kept
    write_atomic(path, json_bytes(data))


def supplement_command(args):
    if args.op == "add":
        item = add(args.workspace, args.title, args.url, args.license, args.note)
        print(f"已登记 / Registered {item['id']} · {item['title']}" if item else "这个链接已经登记过。 / That link is already registered.")
        print("许可允许下载的文件，放进 inputs/references/ 再运行 materials --scan。 / "
              "If the licence allows a download, put the file in inputs/references/ and run materials --scan.")
    elif args.op == "remove":
        remove(args.workspace, args.id)
        print(f"已删除登记 / Removed {args.id}")
    else:
        _, data = load(args.workspace)
        for item in data["items"]:
            print(f"{item['id']} · {item['title']} · {item['url']}" + (f" · {item['license']}" if item.get("license") else ""))
        if not data["items"]:
            print("还没有登记公开课补充。 / No public supplements registered yet.")
    return 0
