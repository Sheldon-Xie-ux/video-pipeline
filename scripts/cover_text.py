#!/usr/bin/env python3
"""封面代码压字：每个比例使用独立底图，AI 只出人和景。

单比例：python3 cover_text.py --base bg-3x4.jpg --ratio 3x4 --lines "标题" --outdir covers/
多比例：用 --base-9x16 / --base-3x4 / --base-4x3 / --base-16x9 分别提供底图。
找不到中文字体、字号低于规范或缺任一底图时失败，不生成假成功结果。
"""
import argparse
import os
import shutil
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

RATIOS = {
    "9x16": (1080, 1920),
    "3x4": (1080, 1440),
    "4x3": (1600, 1200),
    "16x9": (1920, 1080),
}
MIN_FONT = {"9x16": 96, "3x4": 96, "4x3": 80, "16x9": 120}
WHITE = (255, 255, 255)
WARM_YELLOW = (255, 213, 79)
BLACK = (0, 0, 0)
FONT_PATHS = [
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 1),
    ("/System/Library/Fonts/PingFang.ttc", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 0),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
    ("C:/Windows/Fonts/msyhbd.ttc", 0),
    ("C:/Windows/Fonts/msyh.ttc", 0),
]


def find_font(custom=None, index=0):
    if custom:
        if not os.path.isfile(custom):
            raise RuntimeError("指定字体不存在：%s" % custom)
        return custom, index
    for path, idx in FONT_PATHS:
        if os.path.isfile(path):
            return path, idx
    raise RuntimeError("没有找到可用中文字体；请用 --font 指定 Noto Sans CJK、苹方或微软雅黑")


def font_at(size, spec):
    path, idx = spec
    try:
        return ImageFont.truetype(path, size, index=idx)
    except Exception as exc:
        raise RuntimeError("字体加载失败：%s（index=%s）：%s" % (path, idx, exc))


def cover_crop(im, width, height):
    ratio = max(width / float(im.width), height / float(im.height))
    resized = im.resize((max(1, int(im.width * ratio + 0.5)), max(1, int(im.height * ratio + 0.5))), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = int((resized.height - height) * 0.42)
    top = max(0, min(top, resized.height - height))
    return resized.crop((left, top, left + width, top + height))


def fit_text(lines, width, height, spec):
    max_w = width * 0.88
    max_h = height * 0.55
    lo, hi = 24, int(height * 0.22)
    best = None
    tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while lo <= hi:
        mid = (lo + hi) // 2
        font = font_at(mid, spec)
        widest = max(tmp.textlength(text, font=font) for text in lines)
        total_h = mid * 1.16 * len(lines)
        if widest <= max_w and total_h <= max_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    if best is None:
        raise RuntimeError("标题在最小字号下仍无法放入安全区")
    return best


def draw_text_block(im, lines, accent, pos, spec, min_font):
    width, height = im.size
    size = fit_text(lines, width, height, spec)
    if size < min_font:
        raise RuntimeError("标题自适应字号 %dpx 低于该比例下限 %dpx；请缩短标题" % (size, min_font))
    font = font_at(size, spec)
    line_height = int(size * 1.16)
    total = line_height * len(lines)
    if pos == "top":
        y0 = int(height * 0.16)
    elif pos == "bottom":
        y0 = int(height * 0.855) - total
    else:
        y0 = (height - total) // 2
    y0 = max(int(height * 0.125), min(y0, int(height * 0.875) - total))
    draw = ImageDraw.Draw(im)
    stroke = max(6, int(size * 0.065))
    for index, line in enumerate(lines):
        y = y0 + index * line_height
        color = WARM_YELLOW if (accent and index + 1 == accent) else WHITE
        x = (width - draw.textlength(line, font=font)) / 2.0
        draw.text((x, y), line, font=font, fill=color, stroke_width=stroke, stroke_fill=BLACK)
    return size, (y0 / float(height), (y0 + total) / float(height))


def source_for(args, name):
    specific = getattr(args, "base_" + name)
    if args.ratio:
        return specific or args.base
    return specific


def run(args):
    targets = [args.ratio] if args.ratio else list(RATIOS.keys())
    unknown = [name for name in targets if name not in RATIOS]
    if unknown:
        raise RuntimeError("未知比例：%s" % "、".join(unknown))
    if not args.lines or any(not line.strip() for line in args.lines):
        raise RuntimeError("标题行不能为空")
    if args.accent < 0 or args.accent > len(args.lines):
        raise RuntimeError("--accent 必须是 0 或有效标题行号")
    sources = {name: source_for(args, name) for name in targets}
    missing = [name for name, source in sources.items() if not source or not os.path.isfile(source)]
    if missing:
        raise RuntimeError("缺少独立底图：%s；多比例不能用一张底图硬裁" % "、".join(missing))
    spec = find_font(args.font, args.font_index)
    # 在创建输出前先验证字体可加载，避免生成半套结果。
    font_at(32, spec)
    outdir = os.path.abspath(args.outdir)
    if os.path.exists(outdir):
        raise RuntimeError("输出目录必须是不存在的新目录，拒绝覆盖或留下半套封面：%s" % outdir)
    parent = os.path.dirname(outdir)
    os.makedirs(parent, exist_ok=True)
    tempdir = tempfile.mkdtemp(prefix=".cover-pending-", dir=parent)
    rows = []
    try:
        for name in targets:
            width, height = RATIOS[name]
            with Image.open(sources[name]) as source:
                canvas = cover_crop(source.convert("RGB"), width, height)
            size, band = draw_text_block(canvas, args.lines, args.accent, args.pos, spec, MIN_FONT[name])
            pending = os.path.join(tempdir, "%s.jpg" % name)
            canvas.save(pending, quality=94)
            rows.append((name, width, height, size, band, sources[name]))
        # 所有比例都成功后才原子提交新目录；任何前序失败都没有正式 JPG。
        os.replace(tempdir, outdir)
    except Exception:
        shutil.rmtree(tempdir, ignore_errors=True)
        raise

    for name, width, height, size, band, source in rows:
        out = os.path.join(outdir, "%s.jpg" % name)
        print("%-5s %4dx%-4d 字号 %3d  文字区 %.2f-%.2f  底图 %s  输出 %s" %
              (name, width, height, size, band[0], band[1], source, out))
    return 0


def selftest():
    tmp = tempfile.mkdtemp(prefix="cover-selftest-")
    try:
        argv = ["--lines", "企业AI落地", "其实就三步", "--accent", "2", "--outdir", os.path.join(tmp, "out")]
        colors = {"9x16": (245, 230, 211), "3x4": (230, 240, 210), "4x3": (220, 235, 245), "16x9": (245, 225, 220)}
        for name, (width, height) in RATIOS.items():
            base = os.path.join(tmp, name + ".jpg")
            Image.new("RGB", (width, height), colors[name]).save(base)
            argv += ["--base-" + name, base]
        rc = run(parse(argv))
        if rc != 0:
            return 1
        for name, (width, height) in RATIOS.items():
            path = os.path.join(tmp, "out", name + ".jpg")
            with Image.open(path) as image:
                if image.size != (width, height):
                    raise RuntimeError("SELFTEST FAIL：%s 尺寸错误" % name)
        # 最后一个比例损坏时，前几个比例也不得留下正式输出。
        corrupt = os.path.join(tmp, "corrupt.jpg")
        with open(corrupt, "wb") as handle:
            handle.write(b"not an image")
        failing_argv = list(argv)
        index = failing_argv.index("--base-16x9")
        failing_argv[index + 1] = corrupt
        failing_argv += ["--outdir", os.path.join(tmp, "atomic-fail")]
        # 去掉原 outdir，确保两个输出目录互不干扰。
        out_index = failing_argv.index("--outdir", 0, index)
        del failing_argv[out_index:out_index + 2]
        failed = False
        try:
            run(parse(failing_argv))
        except Exception:
            failed = True
        if not failed or os.path.exists(os.path.join(tmp, "atomic-fail")):
            raise RuntimeError("SELFTEST FAIL：后段失败留下了半套正式封面")
        print("SELFTEST PASS（独立底图、字号、字体、尺寸及失败零半套输出通过）")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse(argv=None):
    parser = argparse.ArgumentParser(description="封面代码压字")
    parser.add_argument("--base", help="单比例底图；与 --ratio 搭配")
    for name in RATIOS:
        parser.add_argument("--base-" + name, dest="base_" + name, help=name + " 独立底图")
    parser.add_argument("--lines", nargs="+", help="标题行，2–3 行为宜")
    parser.add_argument("--accent", type=int, default=0, help="第几行用暖黄高亮；0=不高亮")
    parser.add_argument("--pos", choices=["top", "center", "bottom"], default="bottom")
    parser.add_argument("--ratio", choices=list(RATIOS.keys()), help="只出某个比例")
    parser.add_argument("--font", help="中文字体 ttf/ttc 路径；找不到默认中文字体时必须提供")
    parser.add_argument("--font-index", type=int, default=0, help="TTC 字体索引，默认 0")
    parser.add_argument("--outdir", default="covers")
    parser.add_argument("--selftest", action="store_true")
    return parser.parse_args(argv)


def main():
    args = parse()
    try:
        if args.selftest:
            sys.exit(selftest())
        if not args.lines:
            raise RuntimeError("需要 --lines，或使用 --selftest")
        sys.exit(run(args))
    except RuntimeError as exc:
        print("COVER FAIL：%s" % exc, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
