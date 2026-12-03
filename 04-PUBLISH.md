# 04 · 发布

> 发布是所有环节里最容易出事故的地方：会删错作品、会重复发布、会把封面弄丢。
> 这一份的规则都是事故换来的，别省。

## 一、为什么走 CDP，不走 AppleScript

| AppleScript 的坑 | 后果 |
|---|---|
| `front window` 指向不确定 | 看错标签页，操作到别的账号 |
| 设置上传文件必须弹系统对话框 | 无法自动化 |
| `element.click()` 没有用户激活 | Chrome 直接忽略 |

CDP（Chrome DevTools Protocol）能 `DOM.setFileInputFiles` 设置文件、`Runtime.evaluate` 读 DOM、`Page.captureScreenshot` 截图、`Input.dispatchMouseEvent` 发真鼠标。

## 二、环境：必须用独立的浏览器实例

**红线：绝不用你日常用的 Chrome 起 CDP。** 一旦占用，你点 Chrome 图标看到的是空白浏览器（没书签、没登录态），会以为数据丢了。

```bash
# 1. 复制一份 Chrome，改成独立 App（只做一次）
mkdir -p ~/agent-browser
cp -R "/Applications/Google Chrome.app" ~/agent-browser/Chrome-Agent.app
cd ~/agent-browser/Chrome-Agent.app/Contents
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier com.google.Chrome.agent" Info.plist
/usr/libexec/PlistBuddy -c "Set :CFBundleName Chrome Agent" Info.plist
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName Chrome Agent" Info.plist
cd ~/agent-browser && xattr -cr Chrome-Agent.app && codesign --force --deep --sign - Chrome-Agent.app

# 2. 启动（脚本里 DATA_DIR / PROFILE 按自己的改）
cd publish && ./start-cdp.sh

# 3. 第一次：在弹出的窗口里手动登录四个平台，之后登录态留在 profile 里
# 4. 用完关掉
./stop-cdp.sh
```

> Chrome 136+ 不允许在默认配置目录上开 `--remote-debugging-port`，所以必须指定 `--user-data-dir`。这也是为什么要有独立 profile。

## 三、发布流程（每条都别跳）

```bash
# ① 预检：文件存在、有音视频流、标题字数、首帧与封面一致、标题在安全区
node preflight.js --platform douyin --video ../final.mp4 --title "标题" \
  --firstFrameCover ../covers/9x16.jpg --titleTop 0.30 --titleBottom 0.52

# ② 离线 dry-run：只跑本地预检，不连接浏览器、不上传、不发布
node publish.js --platform douyin \
  --video ../final.mp4 --cover ../covers/3x4.jpg --coverH ../covers/4x3.jpg \
  --title "标题≤30字" --desc "正文 #话题"

# ③ 用户明确授权上传：加 --upload，只上传和填表，不点发布
# ④ 用户再次明确授权发布：必须同时写 --upload --publish
# 单独 --publish、--publish false、未知参数和冲突参数都会拒绝执行

# ⑤ 回查：导航到列表 → 刷新 → 按完整标题核对唯一作品链接 → 截图存 evidence/
```

四个脚本：

| 脚本 | 平台 | 参数 |
|---|---|---|
| `publish.js --platform douyin` | 抖音 | video/cover/coverH/title/desc |
| `publish-xhs.js` | 小红书 | video/title/desc（封面只能首帧，见下） |
| `publish-channels.js` | 视频号 | video/cover/desc/short（短标题 ≤16 字） |
| `publish-bili.js` | B站 | video/cover43/cover169/title/desc/declare |

**本地自测和模拟页面不证明真实平台可发。** 换电脑、账号或平台改版后，登录、选择器、上传完成信号、封面、创作声明和列表视觉结果都要重新验收。B站封面/声明自动处理失败时停止，由用户手动完成。

## 四、四平台差异（记住这张表，少返工一半）

| 项 | 抖音 | 小红书 | 视频号 | B站 |
|---|---|---|---|---|
| 标题上限 | 30 | **20** | 短标题 **16** | 80 |
| 正文 | 1000 | 1000 | 1000 | 2000 |
| 封面 | 竖 3:4 + 横 4:3 | **网页版不能传，只能首帧/智能推荐** | 3:4，可上传 | 4:3 + 16:9 |
| 上传完成信号 | 「上传完成」 | 「检测为高清」 | 出现「删除」按钮 | 「上传完成」 |
| 特殊坑 | 常驻"如作品还在上传中"不是状态 | 发布按钮是 `<xhs-publish-btn>`，只能按坐标 | WUJIE 微前端，表单在 Shadow DOM | 创作声明要单独选 |

### 视频号的 Shadow DOM 怎么破

`DOM.setFileInputFiles` 在 Shadow DOM 里无效。有效解法是**页面内造 File**：

```js
// 分块注入 base64（每块 8MB，别一次塞几百 MB）
window.__b64 += "<chunk>";

var b = atob(window.__b64), arr = new Uint8Array(b.length);
for (var i = 0; i < b.length; i++) arr[i] = b.charCodeAt(i);
var file = new File([arr], "视频.mp4", { type: "video/mp4" });
var dt = new DataTransfer(); dt.items.add(file);
input.files = dt.files;                                  // JS 可以写 files
input.dispatchEvent(new Event("change", { bubbles: true }));
```

这是视频号当时验证的页面内构造 File 方案，不是对其他平台的通用保证；换页面或版本后必须重新验收。注意单次 base64 字符串超过约 512MB 会爆 V8，必须分块。

### 小红书封面

网页版**不给自定义封面**。两个选择：
1. 手机端发布补封面；
2. 用首帧兜底（推荐，见下）。

## 五、首帧兜底（最重要的一条）

把封面做成视频前 0.6 秒，所有平台抓首帧时自动就是设计稿：

```bash
python3 scripts/first_frame.py --video final.mp4 \
  --cover cover-9x16.jpg --out final-with-cover.mp4
```

脚本先把源音频 `atrim/apad` 到源视频时长，再延迟 0.6 秒，并按“源视频时长 + 0.6 秒”复验输出总长；流间差和总长误差都必须 ≤0.08 秒。失败会删除本次不完整输出。

好处：视频号丢封面、小红书不能传、B站裁切，三个问题一起解决。代价是开头 0.6 秒静帧——行业常规做法。

## 六、发布后回查（脚本已内置，但要知道它在验什么）

1. 导航到内容管理列表
2. **强制刷新**（防缓存）
3. 按完整标题核对唯一作品链接，不能只匹配标题前缀
4. 截图存 `evidence/时间戳-平台.png`
5. 人眼看截图：标题、时长、封面、可见范围；这些视觉项不是程序自动判定

**没截图等于没发。** 报告里要有图。

## 七、红线

| # | 不许 | 为什么 |
|---|---|---|
| 1 | 用日常 Chrome 起 CDP | 用户以为数据丢了（真实发生过） |
| 2 | 按坐标猜「删除」按钮 | 删过错作品 |
| 3 | 固定 `sleep` 后点发布 | 上传没完，作品丢失 |
| 4 | 一次同时操作两个平台 | 状态串台 |
| 5 | 封面靠平台接口 | 视频号会丢、小红书没有、B站会裁 |
| 6 | 没授权就发布/删除/改可见范围 | 不可逆 |

## 八、失败记录模板（失败时写这一段，别口头说"没成功"）

```
时间：
平台：
操作：上传 / 发布 / 改封面 / 删除
目标作品：（ID + 标题，删除类必填）
现象：（具体，如"点在发布后 URL 未变，按钮仍可点"）
证据：（截图路径 / 控制台报错 / 网络状态）
已排除：
怀疑原因：
下一步：（只给一个方案，不要列三个让人选）
```
