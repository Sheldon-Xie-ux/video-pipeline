# 版本说明

| 项 | 值 |
|---|---|
| 版本 | v1.1.0 |
| 日期 | 2026-12-03 |
| 适用 | 竖屏口播、横屏长视频、切片矩阵；本地制作与四平台安全入口 |
| 环境 | 本地脚本 macOS/Linux；发布脚本 macOS + Node.js 22+；即梦需 Python 3.9+ 与 Pillow |

## 本版变化

- 发布默认改为真正离线：不连接浏览器、不上传；`--upload` 与 `--publish` 分离。
- 四个发布入口统一拒绝未知参数、带值布尔和冲突动作。
- 新增 `scripts/modelverse_image.py`：ModelVerse 单张即梦执行器，默认离线，显式 `--run` 才调用。
- 封面支持并强制多比例独立底图；新增 `--font`，缺字体或字号不达标时失败；整组原子提交，失败不留半套。
- 新增 `scripts/first_frame.py` 统一首帧融合；先补齐/裁齐源音频，再校验输出流间差及“源视频 + 0.6 秒”总长，覆盖短/等长/长音频。Python 与 Node 预检都检查流间差。
- 即梦生图只允许官方 HTTPS endpoint，下载禁止重定向并限制 40MB；图片格式与后缀必须一致。
- 发布浏览器锁定目标平台/空白页，支持 `CDP_PORT`，启动参数包含 `--mute-audio`。
- 发布回查使用完整精确标题；时长、封面和可见范围明确由人工看图验收。
- 移除第三方运行时 npm 依赖，使用 Node.js 22 内置 WebSocket。
- 新增根 `SKILL.md`，供 DSH / WorkBuddy Code CLI / WorkBuddy 桌面按各自方式安装。

## 验证口径

- `preflight.py`、`cover_text.py`、`modelverse_image.py` mock、`publish/test-guard.js`：有本地自测。
- 真实 ModelVerse 目录、直接 API 工具协议和单张即梦：见本次验收记录；不据此推断其他模型能力。
- 四平台真实登录、选择器、上传、封面、声明和发布：**本版不以本地 mock 代替真实平台验收**。
- 剪映草稿自动化：不属于本包，不随包提供核心项目或剪映程序库。
- `transcribe.py`：可选、未验证，另需 faster-whisper 和模型下载。

## 不包含

素材、成片、账号、登录态、Cookie、API Key、模型权重、第三方人脸示例、剪映官方程序库或核心代码。

## 修改规则

规范、脚本和 README 必须同步修改。修改后重跑相关自测，并保留真实用户结果的证据；不能只改文档让能力看起来更强。
