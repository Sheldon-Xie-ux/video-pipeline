#!/usr/bin/env python3
"""ModelVerse 执行器的本地 mock 验收；不使用真实 Key，不访问外网。"""
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from PIL import Image

SCRIPT = Path(__file__).with_name("modelverse_image.py")


def main():
    with tempfile.TemporaryDirectory(prefix="modelverse-image-test-") as tmp:
        root = Path(tmp)
        image_path = root / "mock.jpg"
        Image.new("RGB", (1152, 1536), (240, 220, 190)).save(image_path, "JPEG")
        image_bytes = image_path.read_bytes()
        state = {"generation": 0, "download": 0, "auth": None}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_POST(self):
                if self.path != "/v1/images/generations":
                    self.send_error(404)
                    return
                state["generation"] += 1
                state["auth"] = self.headers.get("Authorization")
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length))
                assert body["model"] == "doubao-seedream-5-0-pro-260628"
                assert body["size"] == "1152x1536"
                assert body["watermark"] is False
                payload = {"model": body["model"], "data": [{"url": "http://127.0.0.1:%d/mock.jpg" % self.server.server_port}], "usage": {"generated_images": 1}}
                encoded = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

            def do_GET(self):
                if self.path != "/mock.jpg":
                    self.send_error(404)
                    return
                state["download"] += 1
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(image_bytes)))
                self.end_headers()
                self.wfile.write(image_bytes)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            env = os.environ.copy()
            env["MODELVERSE_API_KEY"] = "local-test-key"
            env["MODELVERSE_ALLOW_INSECURE_LOCALHOST"] = "1"
            endpoint = "http://127.0.0.1:%d/v1/images/generations" % server.server_port
            common = [sys.executable, str(SCRIPT), "--prompt", "无文字测试底图", "--size", "1152x1536", "--endpoint", endpoint]
            dry_out = root / "dry.jpg"
            subprocess.run(common + ["--out", str(dry_out)], env=env, check=True, capture_output=True, text=True)
            assert state["generation"] == 0 and not dry_out.exists(), "默认模式发生了请求或写图"

            strict_env = env.copy()
            del strict_env["MODELVERSE_ALLOW_INSECURE_LOCALHOST"]
            blocked = subprocess.run(common + ["--out", str(root / "blocked.jpg"), "--run"], env=strict_env, capture_output=True, text=True)
            assert blocked.returncode != 0 and state["generation"] == 0, "非官方 endpoint 未被阻断"

            real_out = root / "actual.jpg"
            subprocess.run(common + ["--out", str(real_out), "--run"], env=env, check=True, capture_output=True, text=True)
            assert state["generation"] == 1 and state["download"] == 1, "实际 mock 次数不是 1"
            assert state["auth"] == "Bearer local-test-key"
            with Image.open(real_out) as image:
                assert image.size == (1152, 1536)
            metadata = json.loads(real_out.with_suffix(".jpg.json").read_text(encoding="utf-8"))
            assert metadata["requestCount"] == 1
            assert "local-test-key" not in json.dumps(metadata)
            print("MODELVERSE MOCK PASS：默认零请求；非官方 endpoint 被阻断；显式 --run 一次生图/下载、尺寸与后缀正确、Key 未落盘")
            return 0
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
