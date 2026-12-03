# 视频生产流水线 Skill

一套可交给 AI Agent 的本地流程：**素材检查 → 剪辑/字幕 → UCloud 即梦底图 → 代码压封面 → 裁切验收 → 四平台安全发布入口**。

本包的重点是门禁：默认离线，费用、上传和发布分别授权；任何一步未验证都不会被写成“已完成”。

## 支持范围

| 模块 | 支持环境 | 当前口径 |
|---|---|---|
| 本地视频、封面、裁切脚本 | macOS / Linux；Windows 需自行准备等价 ffmpeg 环境 | 有本地自测，仍需逐条看成片 |
| UCloud 即梦 | Python 3.9+、Pillow、ModelVerse Key | 默认离线；显式 `--run` 才调用 1 次 |
| 四平台发布脚本 | macOS、独立 Chrome-Agent、Node.js 22+ | 实验性；平台改版后必须重新做真实页面验收 |
| 剪映草稿自动化 | **不包含** | 需另行安装合法上游 Skill、可访问的授权核心项目并通过 `doctor` |

## 安装

```bash
# 本地工具依赖
brew install ffmpeg                 # Linux 使用系统包管理器
python3 -m pip install Pillow

# 发布入口只需要 Node.js 22+，无第三方 npm 运行时依赖
node --version
```

将完整目录安装到 Agent 的 Skill 根目录：

- DeepSeek Harness：项目级 `.agents/skills/video-pipeline/`。
- WorkBuddy Code CLI：项目级 `.codebuddy/skills/video-pipeline/`。
- WorkBuddy 桌面：在“技能 → 添加技能 → 上传技能”中导入平台接受的 Skill 包。

保留 `SKILL.md`、`AGENTS.md`、`LICENSE`、脚本和规范的目录结构。若工作区已有 `AGENTS.md`，先备份并合并规则，不要覆盖。

## 免费自测

```bash
python3 scripts/preflight.py --selftest
python3 scripts/cover_text.py --selftest
python3 scripts/burn_subs.py --selftest
python3 scripts/first_frame.py --selftest
python3 scripts/test_modelverse_image.py
node publish/test-guard.js
```

预期依次包含：`SELFTEST PASS`、`SELFTEST PASS`、`SELFTEST PASS`、`FIRST FRAME SELFTEST PASS`、`MODELVERSE MOCK PASS`、`GUARD PASS`。

转写脚本 `scripts/transcribe.py` 是**可选、未验证模块**：另需 `faster-whisper` 和模型下载，不包含在上述“安装即可用”的范围内。也可以直接使用剪映或妙记导出并校对过的 SRT。

## UCloud 即梦底图

先按配套 [UCloud AI 视频自动化配置任务书](UCloud配置任务书.md) 保存 Key。执行器读取 `MODELVERSE_API_KEY`，或权限为 `600` 的 `~/.config/modelverse/api_key`。

默认只打印计划，**不读 Key、不联网、不生图**：

```bash
python3 scripts/modelverse_image.py \
  --prompt "明亮温暖的现代办公场景，无人物，画面没有任何文字和标志" \
  --size 1152x1536 --out work/cover-base.jpg
```

用户明确批准一张及其费用后，才加 `--run`。每次调用只生成一张；失败不自动重试，输出已存在会拒绝覆盖。

可配置项：

```text
MODELVERSE_API_KEY          # 可选，优先于凭据文件
IMAGE_ENDPOINT=https://api.modelverse.cn/v1/images/generations
IMAGE_MODEL=doubao-seedream-5-0-pro-260628
IMAGE_SIZE=1152x1536
```

## 封面压字

单比例：

```bash
python3 scripts/cover_text.py --base bg-3x4.jpg --ratio 3x4 \
  --lines "企业AI落地" "其实就三步" --accent 2 --outdir covers/
```

多比例必须分别提供底图：

```bash
python3 scripts/cover_text.py \
  --base-9x16 bg-9x16.jpg --base-3x4 bg-3x4.jpg \
  --base-4x3 bg-4x3.jpg --base-16x9 bg-16x9.jpg \
  --lines "企业AI落地" "其实就三步" --accent 2 --outdir covers/
```

找不到中文字体时用 `--font /绝对路径/中文字体.ttf` 指定；TTC 可配 `--font-index`。字体缺失、标题过长导致字号低于规范、缺任一比例底图，都会失败退出。

字幕脚本负责基础渲染；专名、断句、时长、亮背景可读性及音画同步仍需按规范人工验收，不能只看命令退出码。

## 四平台安全状态机

所有发布入口遵循同一规则：

| 命令 | 行为 |
|---|---|
| 不带动作参数，或带 `--dry` | 只做本地 preflight；不连接浏览器、不上传、不发布 |
| `--upload` | 显式上传素材并填表，不点发布 |
| `--upload --publish` | 显式上传并发布，之后回查完整标题与唯一作品链接并保存证据 |
| `--publish` 单独使用 | 拒绝执行 |
| `--publish false`、未知参数、冲突参数 | 拒绝执行 |

离线示例：

```bash
node publish/publish.js --platform douyin --video in.mp4 \
  --cover cover-3x4.jpg --coverH cover-4x3.jpg --title "标题"
node publish/publish-xhs.js --video in.mp4 --title "标题" --desc "正文"
node publish/publish-channels.js --video in.mp4 --cover cover.jpg --short "短标题" --desc "正文"
node publish/publish-bili.js --video in.mp4 --cover43 cover-4x3.jpg \
  --cover169 cover-16x9.jpg --title "标题" --desc "正文"
```

真实上传或发布前，先读 `04-PUBLISH.md`，准备独立浏览器并确认登录账号。`dry-run` 不是“上传试试”；需要上传时必须明确使用 `--upload`。

**当前限制**：真实平台登录、页面选择器、上传信号、封面控件、创作声明、定时发布和列表视觉验收，不因本地自测通过而自动成立。B站控件失败时由用户手动处理。程序回查完整标题与唯一作品链接；时长、封面和可见范围仍需人工看图确认。

## 包内导航

| 文件 | 用途 |
|---|---|
| `SKILL.md` | Agent 执行入口 |
| `AGENTS.md` | 需要合并到工作区的硬规则 |
| `00-PIPELINE.md` | 六阶段流水线 |
| `01-EDIT.md` / `02-SUBTITLE.md` / `03-COVER.md` / `04-PUBLISH.md` | 专项操作与边界 |
| `scripts/` | 预检、可选转写、字幕、即梦、封面和裁切 |
| `publish/` | 四个正式发布入口、统一离线状态机和本地门禁测试 |
| `templates/` | 开工卡和 manifest |
| `specs/` | 验收规范 |

## 许可与发布卫生

代码和原创文档使用 MIT；版权主体见 `LICENSE`。不随包分发第三方人脸素材、账号数据、Cookie、登录态、剪映程序库或核心代码。公开前运行 `python3 scripts/package_public.py --out /新路径/video-pipeline-v1.1.0.zip`，只使用这个白名单 ZIP，不直接打包整个工作目录。

历史项目中的实战记录只代表当时环境，不是当前版本在新机器、新账号上的独立复验结论。
