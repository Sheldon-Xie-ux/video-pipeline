# UCloud ModelVerse + AI 视频自动化配置任务书

> 版本：v1.0｜更新：2026-12-03  
> 适用：DeepSeek Harness（DSH）、WorkBuddy，以及其他支持自定义模型和本地 Skill 的 AI Agent。  
> 目标：模型配置只需 API Key 和本文件；完整视频自动化再提供配套 Skill 包，由 AI 完成检测、配置和验证。
>
> 配套包需为 **video-pipeline-kit v1.1.0 或更新版本**。旧版“不加 --publish”仍可能上传，不能按本任务书的安全口径使用。

| 能力 | 环境要求 |
|---|---|
| 本地视频与封面工具 | macOS / Linux；Python 3.9+、Pillow、ffmpeg / ffprobe |
| 四平台发布入口 | macOS、独立自动化浏览器、Node.js 22+；真实页面仍需逐账号验收 |
| WorkBuddy Code CLI | 项目技能目录 `.codebuddy/skills/`，用户目录 `~/.codebuddy/skills/` |
| 剪映草稿自动化 | 不包含在配套包内；需合法上游 Skill、可访问的授权核心项目、匹配剪映版本并通过 doctor |

---

## 用户只做这一件事

把本文件放进与你的 AI 的**私密对话**，再发送下面这句话；把最后一行换成自己的 Key：

```text
请把附件当作配置任务书执行。自动识别我的系统和 Agent 平台，能由你完成的不要让我手动操作。
只配置和免费验证，不生成付费图片，不上传或发布任何视频。
如果已有配置，先备份，不要覆盖其他模型和规则。
完成后给我一张结果表，不要复述我的 Key。

我的 UCloud ModelVerse API Key 是：<在这里粘贴你的 Key>
```

**配套材料**：视频部分还需要随本说明一起提供的 `video-pipeline-kit-v1` 压缩包。只有本 MD、没有压缩包时，可以先完成模型配置；AI 不应谎称视频 Skill 已安装。

---

# 以下内容交给 AI 执行

## 1. 任务目标与安全边界

你要完成两条彼此独立的配置：

| 配置 | 用途 | 是否必须 |
|---|---|---|
| Agent 聊天模型 | 理解任务、调用工具、执行剪辑和发布流程 | 用户要求“完整配置”时执行 |
| 即梦图像模型 | 生成视频封面的无文字底图 | 必须 |

必须遵守：

1. **不得复述、截图展示或提交到公开仓库的内容**：完整 API Key、凭据文件、Cookie、登录态。
2. 日志和结果表只写 Key 的前后各 4 位，例如 `abcd…wxyz`；更稳妥的是完全不写。
3. 优先使用平台的凭据管理器。不要把 Key 硬编码进源码、Skill、Markdown、Git 或命令参数。
4. 修改已有配置前先备份；只新增或合并，不清空其他提供方、模型和规则。
5. 自动完成你有权限完成的部分。平台禁止自修改时，只给用户一张最小填写卡，不假装已配置。
6. 本任务默认只执行 `/models` 查询和本地自测等免费验证。平台的“测试连接”、聊天或工具调用可能产生少量费用，须先告知并取得许可；用户不允许时标记“未验证”。**实际生图、付费转写、上传、发布、删除和覆盖线上内容，必须另行获得用户明确确认。**
7. 不播放声音，不自动操作正在使用的日常浏览器，不连续盲试。

## 2. 固定服务参数

```text
服务名称：UCloud 优云智算 ModelVerse
OpenAI 兼容 Base URL：https://api.modelverse.cn/v1
模型列表：GET https://api.modelverse.cn/v1/models
聊天接口：POST https://api.modelverse.cn/v1/chat/completions
生图接口：POST https://api.modelverse.cn/v1/images/generations
认证方式：Authorization: Bearer <API_KEY>
```

官方入口：

- API Key 管理：https://console.compshare.cn/light-gpu/api-keys
- 认证说明：https://www.compshare.cn/docs/modelverse/models/common/certificate
- WorkBuddy 模型配置：https://www.workbuddy.ai/docs/zh/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Model-Configuration
- WorkBuddy 技能说明：https://www.workbuddy.ai/docs/zh/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills

## 3. 接收 Key 并检查环境

1. 从用户当前消息读取 Key，只保留在本次执行所需的内存或平台凭据存储中。
2. 检查 Key 是否含空格、换行或中文引号；只清理首尾空白，不改动内部字符。
3. 自动识别：操作系统、Agent 平台、当前工作区、Python 3、网络、文件权限。
4. 检查是否已有 ModelVerse 配置；有则先备份并说明将修改哪一项。
5. 缺少权限时，准确报告“哪一步需要什么权限”，不要反复执行同一条失败命令。

### 即梦专用凭据文件

若平台没有独立凭据管理器，将 Key 保存为：

```text
macOS / Linux：~/.config/modelverse/api_key
Windows：%USERPROFILE%\.config\modelverse\api_key
```

要求：

- macOS / Linux 权限设为 `600`，仅当前用户可读写。
- Windows 使用当前用户私有配置目录，不放进共享目录或项目目录。
- 写入时使用安全的文件写入能力或标准输入，避免让 Key 留在 shell 历史中。
- 支持用环境变量 `MODELVERSE_API_KEY` 覆盖凭据文件；环境变量优先级更高。

## 4. 免费验证 Key，并选择模型

调用 `GET /models`，只输出 HTTP 状态、模型总数和命中的模型 ID，不输出认证头。

模型必须来自本次 `/models` 的真实返回。参考选择：

| 用途 | 首选模型 ID | 选择规则 |
|---|---|---|
| 日常 Agent 任务 | `deepseek-v4.1-flash` | 优先速度和成本；必须再验证工具调用 |
| 复杂任务备选 | `deepseek-v4-pro-0813` | 不在未告知用户的情况下用高价模型替代首选 |
| 封面底图 | `doubao-seedream-5-0-pro-260628` | 当前视频流水线默认验证模型 |

规则：

1. 以上 ID 不存在时，以 `/models` 返回为准，不猜测、不改写大小写。
2. **图片输入不等于图片生成。** 不要把 Seedream 添加成 Agent 的聊天模型。
3. “模型列表可见”只证明鉴权和目录可用，不证明工具调用、视觉或推理能力都正常。
4. 用户允许一次最小测试调用后，Agent 再验证工具调用；失败就停止切换，报告该模型不适合执行自动化任务。未获许可时写“工具调用未验证”，不得擅自产生费用。
5. 免费验证失败时，按下表处理，不生成图片来“试试看”。

| 现象 | 判断与动作 |
|---|---|
| 401 / 403 | Key、权限或账号状态异常；停止并让用户去控制台核对 |
| 404 | 检查 Base URL 是否完整保留 `/v1` |
| 超时 / 网络错误 | 检查网络后只重试一次，不连续请求 |
| 没有目标模型 | 列出真实返回中的同类候选，请用户确认，不虚构模型 ID |
| 配额不足 | 停止收费调用，不自动充值或更换账号 |

## 5A. 配置 DeepSeek Harness（DSH）

> 用户口述“DeepSeek Honeycomb”时，本任务按 **DeepSeek Harness** 处理。

优先使用 DSH 的模型设置界面或平台提供的正式配置能力：

1. 打开“设置 → 模型”。
2. 添加“自定义提供方 / Custom Provider”。
3. 按下表填写：

| 字段 | 值 |
|---|---|
| Provider ID | `ucloud-modelverse` |
| 显示名称 | `UCloud ModelVerse` |
| Base URL | `https://api.modelverse.cn/v1` |
| API 协议 | `openai-completions` |
| API Key | 用户提供的 Key，交给凭据存储，不写进 YAML |
| 模型 | 通过“获取可用模型”选择第 4 节确定的聊天模型 |

4. 保存后，在新会话的模型选择器中选择该模型。
5. 获得最小测试调用的许可后，发送一个简单任务并验证一次真实工具调用。只返回文本不算工具能力通过；未获许可则标记“未验证”。
6. 不把即梦图像模型加入这个聊天模型的 `models` 列表。

如需直接修改 `$DSH_HOME/settings.yaml`：只能由熟悉当前版本配置结构的 AI 合并 `llm-pi-ai.providers`，先备份并运行配置校验。不要整文件覆盖，不要把明文 Key 写进 YAML。配置格式以当前安装版本的 `dsh-llm-pi-ai` 官方说明为准。

## 5B. 配置 WorkBuddy

优先使用 WorkBuddy 官方模型设置页，不手工改 `models.json`：

1. 打开“头像 → 系统设置 → 模型”。
2. 选择“添加模型 → 自定义 / Custom”。
3. 按下表填写：

| 字段 | 值 |
|---|---|
| 提供商 | 自定义 / Custom |
| 显示名称 | `UCloud ModelVerse` |
| 接口地址 | `https://api.modelverse.cn/v1` |
| API Key | 用户提供的 Key |
| 模型名称 | 第 4 节返回的精确聊天模型 ID |
| 自定义协议 | 默认关闭；填完整聊天地址时按当前页面说明处理 |
| 工具调用 | 只有实际验证支持后才开启 |

4. 点击“测试连接”；若当前版本提示会产生调用用量，先取得用户许可。
5. 保存后，在对话的模型选择器中主动选中它；保存配置不会自动切换已有会话。
6. 获得最小测试调用的许可后，再用一个简单工具任务验收。不能只凭“测试连接成功”判定可执行视频自动化；未获许可则标记“未验证”。

如果 Agent 无权操作自己的模型设置页，只给用户展示上面这张表，请用户完成一次填写；不得声称已自动写入。

## 6. 配置即梦封面能力

向视频 Skill 提供以下配置；原脚本若使用同名变量，直接沿用：

```text
MODELVERSE_API_KEY：可选，优先于凭据文件
IMAGE_ENDPOINT=https://api.modelverse.cn/v1/images/generations
IMAGE_MODEL=doubao-seedream-5-0-pro-260628
IMAGE_SIZE=1152x1536
```

生图请求的固定要求：

```json
{
  "model": "doubao-seedream-5-0-pro-260628",
  "prompt": "只描述人物、场景、构图和光线，不要求模型绘制任何文字",
  "size": "1152x1536",
  "n": 1,
  "watermark": false
}
```

配套包 v1.1.0 起使用真实执行器 `scripts/modelverse_image.py`：

```bash
# 默认离线：不读 Key、不联网、不生图
python3 scripts/modelverse_image.py \
  --prompt "明亮温暖的现代办公场景，无人物，画面没有任何文字和标志" \
  --size 1152x1536 --out work/cover-base.jpg

# 用户明确批准一张及费用后，才允许加 --run；失败不自动重试
```

执行器支持 `MODELVERSE_API_KEY` 与权限 600 的凭据文件，输出已存在时拒绝覆盖。

执行规则：

1. 本配置阶段只验证 `/models`，**不要真的生图**。
2. 正式使用时，AI 只生成无文字底图；中文标题、标签和装饰文字全部用本地代码压上去。
3. 有真人参考图时使用图生图保持人脸；参考图和提示词不得带真实客户名、Logo 或隐私信息。
4. 生图前说明预计张数和费用，得到用户确认；先出 1 张验收，再批量。
5. 返回的图片 URL 可能限时有效，验收通过后立即下载到本次任务目录。

## 7. 接入视频 Skill

### 7.1 安装配套包

1. 查找用户是否同时提供配套视频 Skill 目录或压缩包，并核对版本为 v1.1.0 或更新。
2. 没有则暂停本节，请用户补充；不伪造下载地址，不影响前面已完成的模型配置。
3. 解压时保留 `SKILL.md`、目录结构、脚本、规范和 LICENSE。安装到平台支持的 Skill 目录：
   - DSH 项目级：`.agents/skills/video-pipeline/`。
   - WorkBuddy Code CLI 项目级：`.codebuddy/skills/video-pipeline/`。
   - WorkBuddy 桌面：通过“技能 → 添加技能 → 上传技能”导入。
4. 将包内 `AGENTS.md` 的视频规则合并到工作区根规则；已有同名文件先备份并合并，**禁止直接覆盖**。
5. 检查依赖：`ffmpeg`、`ffprobe`、Python 3.9+、Pillow、Node.js 22+。发布运行时使用 Node 内置 WebSocket，不再安装旧版 `ws`。安装系统依赖前先说明并获得权限。
6. 在 Skill 根目录运行免费自测：

```bash
python3 scripts/preflight.py --selftest
python3 scripts/cover_text.py --selftest
python3 scripts/burn_subs.py --selftest
python3 scripts/first_frame.py --selftest
python3 scripts/test_modelverse_image.py
node publish/test-guard.js
```

预期依次包含三次 `SELFTEST PASS`，以及 `FIRST FRAME SELFTEST PASS`、`MODELVERSE MOCK PASS`、`GUARD PASS`。失败就报告实际缺失项，不跳过验收。转写另需 faster-whisper 和模型下载，不属于默认可用范围。

### 7.2 让 Agent 能发现这个 Skill

包根已经包含合规的 `SKILL.md`，放入上述目录后应能被支持本地 Skill 的宿主发现。不要再临时创建一份指向其他绝对路径的包装 Skill，也不要只复制 `SKILL.md` 而漏掉脚本。

如果目录已安装但目录清单未出现，检查 frontmatter、目录层级和当前项目根；仍不出现时重启或刷新宿主技能列表，并如实标记未验证。WorkBuddy 桌面的导入格式以当前官方页面为准，不与 Code CLI 目录混写。

### 7.3 能力边界

- 配套包提供通用剪辑、字幕、封面、裁切和发布工具，**不等于任何电脑都能无界面控制剪映**。
- 特定剪映草稿自动化需要另行安装匹配的剪映版本、授权核心项目及对应 Skill，不能随本任务默认承诺。
- 四平台网页会改版；换电脑、换账号后先跑离线 dry-run。真实登录、选择器、上传、封面、声明和回查必须在另行授权后验收，离线通过不代表真实可发。
- B站封面、创作声明等自定义控件可能需要用户手动确认；不得宣传成绝对无人值守。
- 平台登录、扫码、验证码和二次确认由用户本人完成。

## 8. 配置完成后的验收表

AI 最终只报告以下结果，不复述 Key：

| 检查项 | 通过标准 |
|---|---|
| 凭据保存 | 平台凭据存储可用，或私有文件权限正确；项目中无明文 Key |
| 模型目录 | `/models` 返回成功，目标模型 ID 来自真实响应 |
| DSH / WorkBuddy | 自定义提供方保存成功，新会话能选中目标聊天模型 |
| 工具调用 | 一次真实工具调用成功，不只是文本回答 |
| 即梦配置 | Endpoint、模型 ID、凭据读取路径正确；本阶段未扣生图费用 |
| 视频包 | 文件完整，规则已合并，LICENSE 保留 |
| 本地自测 | 三项 `SELFTEST PASS`、`FIRST FRAME SELFTEST PASS`、`MODELVERSE MOCK PASS` 与 `GUARD PASS` 都有真实输出 |
| 线上安全 | 未上传、未发布、未删除、未覆盖任何作品 |

最终报告分四列：**项目｜成功/失败/未执行｜证据｜下一步**。没验证的项目必须写“未验证”，不能写“完成”。

## 9. 以后做视频，用户只需发这段话

```text
使用 video-pipeline Skill 处理我指定的原始视频。
先读取配套包的 README、流水线和开工卡，保留原片，不叠加旧字幕。
完成粗剪、字幕、封面方案和四平台发布包；即梦只出无文字底图，文字用代码压。
本次先做本地成品和 dry-run，不上传、不发布、不删除任何线上内容。
需要付费生图或转写时，先报数量和费用等我确认。
把成片、封面、文案、平台适配差异和验收证据一起给我。
```

确认正式发布时，再单独说：

```text
我确认发布到：<抖音 / 小红书 / 视频号 / B站，按需填写>。
目标作品是：<新作品，或明确的作品 ID 与标题>。
按已验收版本执行；一次一个平台，等待真实完成信号，发布后回列表核对并截图。任何断言失败立即停止。
```

---

**一句话原则：Key 交给 AI，配置交给 AI，费用和发布决定权留给人。**
