# 给拿到这个包的人

这不是“下载后自动发四个平台”的承诺，而是一套默认离线的视频生产 Skill：本地剪辑/字幕、UCloud 即梦底图、代码压封面、裁切检查，以及带明确授权门的四平台发布入口。

## 最简单的用法

把整个目录作为 Skill 安装：

- DeepSeek Harness：`.agents/skills/video-pipeline/`
- WorkBuddy Code CLI：`.codebuddy/skills/video-pipeline/`
- WorkBuddy 桌面：从“技能 → 添加技能 → 上传技能”导入

然后对 AI 说：

```text
使用 video-pipeline Skill。先读它根目录的 README、00-PIPELINE、AGENTS 和开工卡。
本次只处理本地素材，不生图、不上传、不发布；需要费用或线上动作时先问我。
```

## 免费自测

```bash
python3 scripts/preflight.py --selftest
python3 scripts/cover_text.py --selftest
python3 scripts/test_modelverse_image.py
node publish/test-guard.js
```

看到 `SELFTEST PASS`、`MODELVERSE MOCK PASS`、`GUARD PASS` 只说明本地工具就绪，不代表真实平台已验收。

## 三条安全边界

1. 即梦默认不联网；实际生图必须显式 `--run`，一次一张。
2. 发布脚本默认不连接浏览器；`--upload` 才会上传，`--upload --publish` 才会发布。
3. 转写需额外安装 faster-whisper；剪映草稿能力不在本包内；真实平台控件和发布效果必须另行验收。

详细参数看 `README.md`，发布前看 `04-PUBLISH.md`，每次任务先读 `templates/开工卡.md`。
