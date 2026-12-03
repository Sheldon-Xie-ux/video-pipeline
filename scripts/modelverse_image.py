#!/usr/bin/env python3
"""UCloud ModelVerse 单张封面底图执行器。

默认只打印脱敏计划；只有显式 --run 才发起一次生图请求。
Key 从 MODELVERSE_API_KEY 或 ~/.config/modelverse/api_key 读取，绝不打印。
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

DEFAULT_ENDPOINT = "https://api.modelverse.cn/v1/images/generations"
DEFAULT_MODEL = "doubao-seedream-5-0-pro-260628"
DEFAULT_SIZE = "1152x1536"
OFFICIAL_HOSTS = {"api.modelverse.cn", "api.umodelverse.ai"}
MAX_IMAGE_BYTES = 40 * 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_test_allowed():
    return os.environ.get("MODELVERSE_ALLOW_INSECURE_LOCALHOST") == "1"


def validate_api_endpoint(value):
    parsed = urllib.parse.urlparse(value)
    official = parsed.scheme == "https" and parsed.hostname in OFFICIAL_HOSTS
    local = local_test_allowed() and parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost")
    if not (official or local):
        raise RuntimeError("生图 endpoint 只允许官方 HTTPS 域名；本地 mock 须显式设置测试开关")
    if parsed.path != "/v1/images/generations" or parsed.query or parsed.fragment or parsed.username:
        raise RuntimeError("生图 endpoint 路径、凭据或参数不符合固定接口")


def validate_download_url(value):
    parsed = urllib.parse.urlparse(value)
    secure = parsed.scheme == "https" and bool(parsed.hostname)
    local = local_test_allowed() and parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost")
    if not (secure or local):
        raise RuntimeError("图片下载只允许 HTTPS；本地 mock 须显式设置测试开关")
    if parsed.username:
        raise RuntimeError("图片下载 URL 不得包含用户信息")


def read_key():
    key = os.environ.get("MODELVERSE_API_KEY", "").strip()
    if key:
        return key, "环境变量 MODELVERSE_API_KEY"
    path = Path.home() / ".config" / "modelverse" / "api_key"
    if not path.is_file():
        raise RuntimeError("找不到 ModelVerse API Key；请先按配置任务书保存凭据")
    if os.name == "posix" and (path.stat().st_mode & 0o077):
        raise RuntimeError("凭据文件权限过宽；请先执行 chmod 600 ~/.config/modelverse/api_key")
    key = path.read_text(encoding="utf-8").strip()
    if not key:
        raise RuntimeError("ModelVerse API Key 为空")
    return key, str(path)


def parse_size(value):
    match = re.fullmatch(r"(\d+)x(\d+)", value)
    if not match:
        raise ValueError("size 必须是 宽x高，例如 1152x1536")
    width, height = map(int, match.groups())
    if width < 64 or height < 64 or width * height > 32_000_000:
        raise ValueError("尺寸超出本执行器允许范围")
    return width, height


def reference_data(path_value):
    if not path_value:
        return None
    path = Path(path_value).expanduser().resolve()
    if not path.is_file():
        raise RuntimeError("参考图不存在：%s" % path)
    suffix = path.suffix.lower().lstrip(".")
    mime = "jpeg" if suffix in ("jpg", "jpeg") else suffix
    if mime not in ("jpeg", "png", "webp"):
        raise RuntimeError("参考图仅支持 jpg、png、webp")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return "data:image/%s;base64,%s" % (mime, encoded)


def request_once(endpoint, key, body):
    validate_api_endpoint(endpoint)
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=300) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # 不回显请求头、Key 或完整远端响应，避免把签名 URL 写进日志。
        raise RuntimeError("ModelVerse 返回 HTTP %s；未自动重试" % exc.code)
    except urllib.error.URLError as exc:
        raise RuntimeError("ModelVerse 网络错误：%s；未自动重试" % exc.reason)


def download_once(url, target):
    validate_download_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": "video-pipeline-kit/1.0"})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=180) as response:
        declared = int(response.headers.get("Content-Length") or 0)
        if declared > MAX_IMAGE_BYTES:
            raise RuntimeError("图片超过 40MB 下载上限")
        data = response.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            raise RuntimeError("图片超过 40MB 下载上限")
        target.write_bytes(data)


def run(args):
    expected_size = parse_size(args.size)
    out = Path(args.out).expanduser().resolve()
    metadata_path = out.with_suffix(out.suffix + ".json")
    if out.exists() or metadata_path.exists():
        raise RuntimeError("输出已存在，拒绝覆盖：%s" % out)
    reference = reference_data(args.reference)
    endpoint = args.endpoint
    if not args.run:
        print("OFFLINE DRY-RUN | ModelVerse 单张生图计划")
        print("模型：%s" % args.model)
        print("尺寸：%s" % args.size)
        print("参考图：%s" % ("已提供" if reference else "无"))
        print("输出：%s" % out)
        print("未读取 Key、未联网、未生图。确认费用和次数后显式加 --run。")
        return 0

    key, credential_source = read_key()
    body = {
        "model": args.model,
        "prompt": args.prompt,
        "size": args.size,
        "n": 1,
        "watermark": False,
    }
    if reference:
        body["image"] = reference
    payload = request_once(endpoint, key, body)
    data = payload.get("data") or []
    if len(data) != 1 or not data[0].get("url"):
        raise RuntimeError("生图响应没有且只有一张可下载图片；未自动重试")

    out.parent.mkdir(parents=True, exist_ok=True)
    partial = out.with_name(out.name + ".part")
    try:
        download_once(data[0]["url"], partial)
        with Image.open(partial) as image:
            image.load()
            actual_size = image.size
            image_format = image.format
            if actual_size != expected_size:
                raise RuntimeError("返回尺寸 %sx%s 与请求 %s 不一致" % (actual_size[0], actual_size[1], args.size))
            if image_format not in ("JPEG", "PNG", "WEBP"):
                raise RuntimeError("返回图片格式不支持：%s" % image_format)
            expected_extensions = {"JPEG": {".jpg", ".jpeg"}, "PNG": {".png"}, "WEBP": {".webp"}}
            if out.suffix.lower() not in expected_extensions[image_format]:
                raise RuntimeError("输出后缀 %s 与实际格式 %s 不一致" % (out.suffix, image_format))
        partial.replace(out)
    finally:
        if partial.exists():
            partial.unlink()

    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    metadata = {
        "endpoint": endpoint,
        "credentialSource": credential_source,
        "model": args.model,
        "requestedSize": args.size,
        "actualSize": list(expected_size),
        "referenceProvided": bool(reference),
        "watermarkRequested": False,
        "requestCount": 1,
        "responseModel": payload.get("model"),
        "created": payload.get("created"),
        "usage": payload.get("usage"),
        "output": str(out),
        "sha256": digest,
        "billingNote": "实付金额未取得；历史估算不代表实际账单",
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print("MODELVERSE IMAGE PASS | %s | %s" % (args.model, args.size))
    print(out)
    print("sha256：" + digest)
    return 0


def parse():
    parser = argparse.ArgumentParser(description="UCloud ModelVerse 单张封面底图执行器")
    parser.add_argument("--prompt", required=True, help="只描述人物/场景/构图/光线，不要求模型画字")
    parser.add_argument("--out", required=True, help="新图片路径；已存在则拒绝覆盖")
    parser.add_argument("--reference", help="可选图生图参考图")
    parser.add_argument("--size", default=os.environ.get("IMAGE_SIZE", DEFAULT_SIZE))
    parser.add_argument("--model", default=os.environ.get("IMAGE_MODEL", DEFAULT_MODEL))
    parser.add_argument("--endpoint", default=os.environ.get("IMAGE_ENDPOINT", DEFAULT_ENDPOINT))
    parser.add_argument("--run", action="store_true", help="实际发起一次可能收费的生图；默认完全离线")
    return parser.parse_args()


def main():
    try:
        return run(parse())
    except (RuntimeError, ValueError) as exc:
        print("MODELVERSE IMAGE FAIL：%s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
