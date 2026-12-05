"""Generate project integration files from the Max sources."""
import json
import sys
from pathlib import Path

from .portable import json_bytes, local_file, write_atomic
from .review import ROLES
from .workspace import demand


ROOT = Path(__file__).resolve().parents[1]
AGENTS = (*ROLES, "animator")  # reviewers are read-only; the animator writes media
SKILLS = ("max-start", "max-continue", "max-review", "max-pedagogy")


def role_source(root, role):
    path = f"tutormax/agents/{role}.md"
    text = local_file(root, path).read_text(encoding="utf-8")
    header, divider, body = text[4:].partition("\n---\n")
    demand(text.startswith("---\n") and divider and body.strip(), f"Invalid role source: {path}")
    fields = dict(line.split(":", 1) for line in header.splitlines())
    fields = {key: value.strip() for key, value in fields.items()}
    demand(fields.get("name") == role and fields.get("description") and fields.get("read_only") in ("true", "false"),
           f"{path} needs name, description and read_only: true or false")
    demand(fields["read_only"] == "true" or role not in ROLES, f"{path}: reviewers must stay read-only")
    return fields["description"], body, fields["read_only"] == "true", fields.get("model", "inherit")


def quoted(text):
    return json.dumps(text, ensure_ascii=False).replace("\x7f", r"\u007f")


def codex_role(role, description, body, read_only=True):
    # TOML basic strings share JSON escapes. Keep the Markdown line breaks readable.
    escaped = "\n".join(quoted(line)[1:-1] for line in body.removeprefix("\n").split("\n"))
    return (f'name = {quoted(role)}\ndescription = {quoted(description)}\n'
            f'sandbox_mode = "{"read-only" if read_only else "workspace-write"}"\ndeveloper_instructions = """\n{escaped}"""\n')


def hook_configs(root):
    rules = json.loads(local_file(root, "tutormax/hooks.json").read_bytes())
    claude, codex = {}, {}
    for event, rule in rules.items():
        hook = rule["hook"]
        policy = rule["on_error"]
        demand(hook in ("session-start", "pre-commit-guard") and policy in ("allow", "block"),
               f"Invalid hook rule for {event}")
        args = f"{policy} {hook}"
        handler = {"type": "command", "timeout": rule["timeout"]}
        claude[event] = [{"matcher": rule["matcher"], "hooks": [{
            **handler, "command": f'sh "${{CLAUDE_PROJECT_DIR:-.}}/tutormax/run_hook.sh" {args}',
        }]}]
        codex[event] = [{"matcher": rule["matcher"], "hooks": [{
            **handler, "command": f"sh tutormax/run_hook.sh {args} --client codex",
            "commandWindows": rf"cmd.exe /d /c tutormax\run_hook.cmd {args} --client codex",
        }]}]
    return claude, codex


def existing_bytes(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def config_bytes(path, hooks):
    original = existing_bytes(path)
    config = {} if original is None else json.loads(original)
    demand(isinstance(config, dict), f"{path.name} must contain a JSON object")
    if config.get("hooks") == hooks:
        return original
    config["hooks"] = hooks
    return json_bytes(config)


def generated_files(root):
    files = {}
    for role in AGENTS:
        description, body, read_only, model = role_source(root, role)
        tools = "Read, Glob, Grep" if read_only else "Read, Glob, Grep, Write, Edit, Bash"
        claude = (f"---\nname: {role}\ndescription: {quoted(description)}\n"
                  f"tools: {tools}\nmodel: {model}\n---\n{body}")
        files[Path(f".claude/agents/{role}.md")] = claude.encode("utf-8")
        files[Path(f".codex/agents/{role}.toml")] = codex_role(role, description, body, read_only).encode("utf-8")
    for name in SKILLS:
        skill = f"skills/{name}/SKILL.md"
        content = local_file(root, f"tutormax/{skill}").read_bytes()
        files[Path(".claude", skill)] = content
        files[Path(".agents", skill)] = content
    claude_hooks, codex_hooks = hook_configs(root)
    for relative, hooks in ((Path(".claude/settings.json"), claude_hooks), (Path(".codex/hooks.json"), codex_hooks)):
        files[relative] = config_bytes(root / relative, hooks)
    return files


def pending_updates(root):
    return {relative: data for relative, data in generated_files(root).items()
            if existing_bytes(root / relative) != data}


def sync_command(check):
    updates = pending_updates(ROOT)
    if check and updates:
        for relative in updates:
            print(f"需同步 / Out of date: {relative.as_posix()}", file=sys.stderr)
        print("运行 / Run: python3 -m tutormax sync", file=sys.stderr)
        return 1
    failed = False
    for relative, data in updates.items():
        try:
            write_atomic(ROOT / relative, data)
        except OSError as error:
            failed = True
            print(f"无法写入 / Cannot write {relative.as_posix()}: {error.strerror}", file=sys.stderr)
        else:
            print(f"已更新 / Updated: {relative.as_posix()}")
    if not updates:
        print("配置已同步 / Integration files are up to date.")
    return int(failed)
