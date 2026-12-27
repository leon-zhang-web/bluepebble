"""Build Blue Pebble's single remote module from the standalone modules."""

import argparse
import re
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "all.sgmodule"
REPO = "leon-zhang-web/bluepebble"
RAW = f"https://raw.githubusercontent.com/{REPO}/"
SECTIONS = ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "MITM")


@lru_cache(maxsize=None)
def pin_script(url):
    """Only publish JS bytes that exist in a retrievable Git revision."""
    match = re.fullmatch(re.escape(RAW) + r"main/(js/[\w./-]+\.js)", url)
    if not match or ".." in match[1].split("/"):
        raise ValueError(f"脚本必须位于本仓库 js/ 内: {url}")
    path = match[1]
    source = ROOT / path
    if not source.is_file() or source.resolve() != source:
        raise ValueError(f"脚本不存在或为符号链接: {path}")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)

    revision = git("log", "-1", "--format=%H", "--", path).decode().strip()
    if not revision or git("show", f"{revision}:{path}") != source.read_bytes():
        raise ValueError(f"请先提交脚本再构建合集: {path}")
    return f"{RAW}{revision}/{path}"


def script_entry(line, pin):
    name, sep, body = line.partition("=")
    name = name.strip()
    if not name or not sep:
        raise ValueError("脚本缺少名称或等号")
    options = {}
    # Regexes may contain commas, e.g. {1,3}. Split only before another key.
    for part in re.split(r",\s*(?=[\w-]+=)", body.strip()):
        key, sep, value = part.partition("=")
        key, value = key.strip().lower(), value.strip()
        if not sep or not value or key in options:
            raise ValueError(f"脚本参数无效或重复: {key}")
        options[key] = value
    if not all(key in options for key in ("type", "pattern", "script-path")):
        raise ValueError("脚本缺少 type、pattern 或 script-path")
    options["script-path"] = pin(options["script-path"])
    output = name + " = " + ",".join(f"{k}={v}" for k, v in options.items())
    keys = [("name", name.casefold()), ("route", options["type"], options["pattern"])]
    return keys, tuple(sorted(options.items())), output


def entry(section, line, pin):
    if section == "Script":
        return script_entry(line, pin)
    if section == "Rule":
        fields = [field.strip() for field in line.split(",")]
        kind = fields[0].upper()
        if kind == "FINAL":
            raise ValueError("合集不允许覆盖主配置的 FINAL 规则")
        if len(fields) < 3 or not all(fields):
            raise ValueError("网络规则缺少匹配条件或策略")
        match = fields[1].casefold() if kind.startswith("DOMAIN") else fields[1]
        return [(kind, match)], tuple(fields[2:]), line
    if section == "Header Rewrite":
        parts = line.split(None, 4)
        if len(parts) != 5 or parts[0] not in ("http-request", "http-response") or parts[2] != "header-replace":
            raise ValueError("头部重写仅支持指定方向、模式、字段和值的 header-replace")
        return [(parts[0], parts[1], parts[3].lower())], parts[4], line
    # URL rewrites use the pattern as key, body rewrites also have a direction.
    columns = 1 if section == "URL Rewrite" else 2
    parts = line.split(None, columns)
    if len(parts) != columns + 1:
        raise ValueError("重写规则不完整")
    return [tuple(parts[:-1])], parts[-1], line


def merge(sources, pin=pin_script):
    sections = {name: [] for name in SECTIONS}
    hosts, seen = {}, {}
    names = []
    for filename, text in sources:
        section = None
        count = 0
        names.append(Path(filename).stem)
        for number, raw in enumerate(text.splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith(("#", ";", "//")):
                continue
            where = f"{filename}:{number}"
            if line.startswith("[") and line.endswith("]"):
                section = next((s for s in SECTIONS if s.lower() == line[1:-1].strip().lower()), None)
                if section is None:
                    raise ValueError(f"{where} 不支持的分区 {line}")
                continue
            if not section:
                raise ValueError(f"{where} 缺少分区")
            if section == "MITM":
                match = re.fullmatch(r"hostname\s*=\s*%APPEND%\s+(.+)", line, re.I)
                if not match:
                    raise ValueError(f"{where} MITM 仅支持 hostname = %APPEND% 域名列表")
                for host in match[1].split(","):
                    host = host.strip().lower()
                    if not re.fullmatch(r"(?:\*\.)?[\w-]+(?:\.[\w-]+)+", host):
                        raise ValueError(f"{where} 无效的 MITM 主机名 {host!r}")
                    hosts[host] = None
                continue
            count += 1
            try:
                keys, value, output = entry(section, line, pin)
            except ValueError as exc:
                raise ValueError(f"{where} {exc}") from exc
            duplicate = False
            for key in keys:
                previous, origin = seen.setdefault((section, key), (value, where))
                if previous != value:
                    raise ValueError(f"[{section}] 冲突: {origin} 与 {where} ({key})")
                if origin != where:
                    duplicate = True
            if not duplicate:
                sections[section].append(output)
        if not count:
            raise ValueError(f"{filename} 没有可用规则")
    if not names:
        raise ValueError("没有找到 modules/*.sgmodule")
    if hosts:
        sections["MITM"].append("hostname = %APPEND% " + ",".join(hosts))

    result = ["#!name=Blue Pebble", "#!desc=全量合集 · " + "、".join(names),
              f"#!homepage=https://github.com/{REPO}", "# 由 scripts/build.py 生成，请修改 modules/ 下的源文件。"]
    for section, lines in sections.items():
        if lines:
            result.extend(["", f"[{section}]", *lines])
    return "\n".join(result) + "\n"


def build():
    paths = sorted((ROOT / "modules").glob("*.sgmodule"))
    return merge((p.name, p.read_text(encoding="utf-8-sig")) for p in paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="检查已生成的文件，不写入")
    args = parser.parse_args()
    try:
        data = build().encode("utf-8")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    if OUTPUT.is_file() and OUTPUT.read_bytes() == data:
        print("all.sgmodule 已是最新版本")
    elif args.check:
        parser.error("all.sgmodule 缺失或已过期")
    else:
        OUTPUT.write_bytes(data)
        print(f"已生成 all.sgmodule ({len(data)} bytes)")


if __name__ == "__main__":
    main()
