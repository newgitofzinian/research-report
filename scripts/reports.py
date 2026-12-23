"""科研阶段报告本地归档。仅使用标准库。"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def instant(value):
    t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(t.tzinfo is not None, "时间须含时区")
    return t


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def latest(records, series):
    return max((m for m in records.values() if m["series"] == series),
               key=lambda m: (instant(m["end"]), m["number"], m["version"]),
               default=None)


def read(root, verify=False):
    records = {}
    for folder in sorted(root.glob("REPORT-*")):
        require(not folder.is_symlink() and folder.is_dir(), "档案目录异常")
        versions = list(folder.glob("v*"))
        require(versions, f"缺少版本 {folder}")
        for i in range(1, len(versions) + 1):
            path = folder / f"v{i}"
            meta = path / "metadata.json"
            require(not path.is_symlink() and not meta.is_symlink(), "拒绝链接")
            m = json.loads(meta.read_text(encoding="utf8"))
            key = path.relative_to(root).as_posix()
            require(key == m["id"] == f"REPORT-{m['number']:04d}/v{i}"
                    and m["version"] == i, f"编号不符 {key}")
            if verify:
                files = {}
                for p in path.iterdir():
                    require(not p.is_symlink() and p.is_file(), f"异常文件 {p}")
                    if p != meta:
                        files[p.name] = digest(p)
                require("report.md" in files and files == m["files"], f"内容不符 {key}")
            records[key] = m
    for m in records.values():
        if m.get("previous"):
            require(m["previous"] in records, "缺少增量来源")
    return records


def save(root, records, data):
    body = data.pop("body")
    attachments = data.pop("attachments", [])
    revision = data.pop("revise", None)
    fields = {"series", "title", "start", "end", "baseline"}
    require(set(data) - {"sources", "previous"} == fields, "请检查元数据字段")
    require(all(isinstance(s, str) and s.strip() for s in
                [body, *(data[k] for k in fields)]), "正文和元数据须为非空文本")
    require(isinstance(data["sources"], list) and data["sources"] and
            all(isinstance(x, str) and x.strip() for x in data["sources"]), "缺少来源")
    require(isinstance(attachments, list), "附件须为数组")
    require(instant(data["start"]) <= instant(data["end"]), "区间倒置")
    number = max((m["number"] for m in records.values()), default=0) + 1
    version = 1
    if revision is not None:
        old = records[revision]
        number, version = old["number"], old["version"] + 1
        require(all(old[k] == data[k] for k in ("series", "start", "end")),
                "修订不可改变主题或区间")
        if old.get("previous"):
            data.setdefault("previous", old["previous"])
        require(data.get("previous") == old.get("previous"), "修订不可改变增量来源")
    elif "previous" in data:
        last = latest(records, data["series"])
        require(last and last["id"] == data["previous"] and
                instant(last["end"]) == instant(data["start"]) < instant(data["end"]),
                "增量基线或区间不符，请重读")
    key = f"REPORT-{number:04d}/v{version}"
    target = root / key
    require(not target.exists() and not target.is_symlink(), "版本已存在，请重读")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "version"
        stage.mkdir()
        (stage / "report.md").write_text(body, encoding="utf8")
        for name in attachments:
            source = Path(name)
            dest = stage / source.name
            require(source.is_file() and not source.is_symlink() and not dest.exists()
                    and source.name.casefold() != "metadata.json", "附件重名或不可用")
            shutil.copyfile(source, dest)
        data.update(id=key, number=number, version=version,
                    created=dt.datetime.now().astimezone().isoformat(),
                    files={p.name: digest(p) for p in stage.iterdir()})
        (stage / "metadata.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
        if version == 1:
            bundle = Path(tmp) / "bundle"
            bundle.mkdir()
            stage.rename(bundle / "v1")
            bundle.rename(target.parent)
        else:
            stage.rename(target)
    print(key, flush=True)


def index(records):
    rows = ["# 科研阶段汇报", ""]
    for m in sorted(records.values(), key=lambda x: instant(x["created"]), reverse=True):
        key = m["id"]
        label = " · ".join(" ".join(m[k].split()) for k in ("series", "title"))
        rows.append(f"- {m['created']} [{key}]({key}/report.md) {label} "
                    f"（{m['start']} 至 {m['end']}）")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("action", choices=["save", "latest", "check", "sync"])
    parser.add_argument("--series")
    args = parser.parse_args()
    root = args.root
    require(not root.is_symlink(), "拒绝链接目录")
    lock = root / ".writing"
    page = root / "INDEX.md"
    require(not page.is_symlink(), "拒绝链接索引")
    if args.action in ("latest", "check"):
        require(not lock.exists(), "正在写入")
        records = read(root, args.action == "check")
        if args.action == "latest":
            require(args.series, "请指定 --series")
            print(json.dumps(latest(records, args.series), ensure_ascii=False))
        else:
            require(page.read_text(encoding="utf8") == index(records), "索引不一致")
            print("OK", len(records))
        return
    root.mkdir(parents=True, exist_ok=True)
    lock.mkdir()
    try:
        records = read(root, True)
        if page.exists():
            prior = page.read_text(encoding="utf8")
            require(prior.startswith("# 科研阶段汇报\n") and
                    set(re.findall(r"\[(REPORT-\d+/v\d+)\]", prior)) <= records.keys(),
                    "未知索引或原件缺失")
            require(args.action == "sync" or prior == index(records), "索引待同步")
        if args.action == "save":
            save(root, records, json.load(sys.stdin))
            records = read(root, True)
        require(records, "无档案")
        tmp = lock / "INDEX.md"
        tmp.write_text(index(records), encoding="utf8")
        os.replace(tmp, page)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"归档操作失败：{error}")
