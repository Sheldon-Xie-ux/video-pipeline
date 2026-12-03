#!/usr/bin/env python3
"""按逐文件白名单生成公开 ZIP；拒绝链接、未登记文件和常见凭据模式。"""
import argparse
import hashlib
from pathlib import Path
import re
import sys
import zipfile

ALLOWED = [
    ".gitignore", "AGENTS.md", "SKILL.md", "LICENSE", "README.md", "FOR-FRIEND.md",
    "VERSION.md", "00-PIPELINE.md", "01-EDIT.md", "02-SUBTITLE.md", "03-COVER.md",
    "04-PUBLISH.md", "UCloud配置任务书.md",
    "scripts/preflight.py", "scripts/burn_subs.py", "scripts/crop_check.py",
    "scripts/transcribe.py", "scripts/modelverse_image.py", "scripts/test_modelverse_image.py",
    "scripts/cover_text.py", "scripts/package_public.py", "scripts/first_frame.py",
    "templates/开工卡.md", "templates/manifest.json",
    "specs/发布坑位清单.md", "specs/封面规范.md", "specs/发布自检清单.md", "specs/字幕规范.md",
    "publish/preflight.js", "publish/fill-channels.js", "publish/inject-file.js",
    "publish/inject-image.js", "publish/stop-cdp.sh", "publish/mode.js",
    "publish/test-guard.js", "publish/publish-xhs.js", "publish/start-cdp.sh",
    "publish/publish-channels.js", "publish/publish.js", "publish/publish-bili.js",
    "publish/publish-guard.js", "publish/lib.js", "publish/package.json", "publish/package-lock.json",
]
FORBIDDEN = [
    re.compile(r"/" + "Users" + r"/[^/\s]+"),
    re.compile(r"\$" + "HOME" + "/Desktop"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\."),
    re.compile(r"\b(?:sk|ghp|gho|ghu|ghs|ghr|glpat)-[A-Za-z0-9_]{16,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bBearer\s+(?!<)[A-Za-z0-9._-]{16,}"),
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|cookie|secret)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
    re.compile(r"\b[A-Za-z0-9]{24,}-[A-Za-z0-9-]{20,}\b"),
]


def main():
    parser = argparse.ArgumentParser(description="生成 video-pipeline 公开白名单 ZIP")
    parser.add_argument("--out", required=True, help="新 ZIP 路径；已存在则拒绝覆盖")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = Path(args.out).expanduser().resolve()
    if out.exists():
        raise RuntimeError("输出已存在，拒绝覆盖：" + str(out))

    files = []
    for name in ALLOWED:
        candidate = root / name
        if candidate.is_symlink() or not candidate.is_file():
            raise RuntimeError("白名单文件缺失或是符号链接：" + name)
        resolved = candidate.resolve(strict=True)
        try:
            resolved.relative_to(root)
        except ValueError:
            raise RuntimeError("白名单文件解析后越出根目录：" + name)
        files.append((name, candidate))

    for name, path in files:
        text = path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN:
            if pattern.search(text):
                raise RuntimeError("公开扫描阻断：" + name + " 命中规则 " + str(FORBIDDEN.index(pattern) + 1))

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in files:
            # zipfile.write 保留源文件权限，shell 脚本解压后仍可执行。
            archive.write(path, name)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print("PUBLIC PACKAGE PASS | %d 个逐文件白名单项目" % len(files))
    print(out)
    print("sha256：" + digest)
    print("未登记文件、node_modules、evidence、examples 和符号链接均未纳入；已完成指定敏感模式扫描，不等于穷举所有密钥形式")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, UnicodeDecodeError) as exc:
        print("PUBLIC PACKAGE FAIL：" + str(exc), file=sys.stderr)
        sys.exit(1)
