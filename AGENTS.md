# 视频生产与发布 · Agent 强制规则

> 把这个文件放到你的 agent 工作区根目录（Claude Code 读 `CLAUDE.md`，Codex/DSH 读 `AGENTS.md`）。
> 只要文件名对，agent 每次开工都会自动读它。

## 一、唯一入口

任何剪辑、字幕、封面、上传、发布、改封面、删除作品的动作，必须：

1. 先读 `README.md` 和 `templates/开工卡.md`。
2. 用 `scripts/` 和 `publish/` 里的脚本；**禁止**临时写 `/tmp/xxx.sh` 绕过校验。
3. 成片必须先过 `scripts/preflight.py`，发布前必须过 `publish/preflight.js`。
4. 等真实上传完成信号；**禁止**固定 sleep 后直接点发布。
5. 发布后必须回列表核对作品，截图存 `publish/evidence/`。
6. 删除、覆盖、发布，必须用户单独说一句授权；没授权就只做 dry-run。
7. 任一步断言失败立刻停，不得连续盲试。
8. 自动化浏览器只能用独立实例（`start-cdp.sh`），不得占用用户日常浏览器。

## 二、四条铁律（违反即事故）

| # | 铁律 | 反面案例 |
|---|---|---|
| 1 | **没验收等于没做完**。「clicked」「页面跳了」「投递成功」都不是结果 | 点了发布，列表中没作品 |
| 2 | **重剪从原片开始**，不在已烧字幕的成片上叠 | 出现双字幕 |
| 3 | **封面文字全用代码压**，不让 AI 画字 | 乱码英文、错字 |
| 4 | **危险操作先锁对象**：平台 + 作品 ID + 标题 + 时间，任一不符即停 | 按坐标猜删除按钮，删错作品 |

## 三、默认值

- 默认离线 dry-run：只做本地预检，不连接浏览器、不上传；上传必须显式 `--upload`，发布必须同时 `--upload --publish`。
- 默认单平台单次：一次只动一个平台、一个作品。
- 默认给证据：交付时附首帧、裁切模拟图、字幕亮背景帧、列表截图。
- 报告里区分：**已验证事实 / 推断 / 未知**，不许混。

## 四、自测

```bash
python3 scripts/preflight.py --selftest
python3 scripts/cover_text.py --selftest
python3 scripts/burn_subs.py --selftest
python3 scripts/first_frame.py --selftest
python3 scripts/test_modelverse_image.py
node publish/test-guard.js
```

六项都通过，才说明本地基础环境就绪；即梦真实出图、剪映原生能力和四平台真实发布仍需分别验收。
