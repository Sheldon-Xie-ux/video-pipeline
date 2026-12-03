#!/usr/bin/env python3
"""把设计封面作为视频前 0.6 秒首帧，并保持音视频时长一致。"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(command):
    subprocess.run(command, check=True)


def probe(path):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,duration:format=duration", "-of", "json", str(path),
    ], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def duration_check(path, expected=None):
    meta = probe(path)
    video = next((s for s in meta.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = next((s for s in meta.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise RuntimeError("输出缺视频流或音频流")
    vd, ad = float(video.get("duration", 0)), float(audio.get("duration", 0))
    if vd <= 0 or ad <= 0:
        raise RuntimeError("无法读取独立的音视频流时长")
    delta = abs(vd - ad)
    if delta > 0.08:
        raise RuntimeError("音视频流时长差 %.3fs，超过 0.08s" % delta)
    if expected is not None:
        if abs(vd - expected) > 0.08 or abs(ad - expected) > 0.08:
            raise RuntimeError("输出总长应为 %.3fs，实际视频 %.3fs、音频 %.3fs" % (expected, vd, ad))
    return vd, ad, delta


def mux(video, cover, out):
    video = Path(video).expanduser().resolve()
    cover = Path(cover).expanduser().resolve()
    out = Path(out).expanduser().resolve()
    if out.suffix.lower() != ".mp4":
        raise RuntimeError("输出必须是新 .mp4 文件")
    if out.exists():
        raise RuntimeError("输出已存在，拒绝覆盖：" + str(out))
    source = probe(video)
    stream = next((s for s in source.get("streams", []) if s.get("codec_type") == "video"), None)
    if not stream:
        raise RuntimeError("原视频没有视频流")
    width, height = int(stream["width"]), int(stream["height"])
    source_duration = float(stream.get("duration") or source.get("format", {}).get("duration") or 0)
    if source_duration <= 0:
        raise RuntimeError("无法读取源视频时长，拒绝合成")
    expected_duration = source_duration + 0.6
    cover_stream = next((s for s in probe(cover).get("streams", []) if s.get("codec_type") == "video"), None)
    if not cover_stream:
        raise RuntimeError("封面无法读取为图片")
    cover_ratio = float(cover_stream["width"]) / float(cover_stream["height"])
    if abs(cover_ratio - width / float(height)) > 0.002:
        raise RuntimeError("封面比例与视频画布不一致；请使用对应比例底图，禁止拉伸")
    out.parent.mkdir(parents=True, exist_ok=True)
    filter_graph = (
        "[0:v]scale=%d:%d,setsar=1,trim=duration=0.6,setpts=PTS-STARTPTS[a];"
        "[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v];"
        "[1:a]atrim=duration=%.6f,apad=whole_dur=%.6f,adelay=600:all=1[aud]"
    ) % (width, height, source_duration, source_duration)
    try:
        run([
            "ffmpeg", "-v", "error", "-loop", "1", "-t", "0.6", "-i", str(cover),
            "-i", str(video), "-filter_complex", filter_graph,
            "-map", "[v]", "-map", "[aud]", "-c:v", "libx264", "-crf", "18",
            "-c:a", "aac", "-t", "%.6f" % expected_duration, "-movflags", "+faststart", str(out),
        ])
        vd, ad, delta = duration_check(out, expected_duration)
    except Exception:
        if out.exists():
            out.unlink()
        raise
    print("FIRST FRAME PASS | 期望 %.3fs | 视频 %.3fs | 音频 %.3fs | 差值 %.3fs" % (expected_duration, vd, ad, delta))
    print(out)
    return 0


def selftest():
    tmp = Path(tempfile.mkdtemp(prefix="first-frame-test-"))
    try:
        cover = tmp / "cover.jpg"
        run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0xF5E6D3:s=320x180",
             "-frames:v", "1", "-q:v", "2", str(cover)])
        for label, audio_duration in (("short", 0.6), ("equal", 1.2), ("long", 2.0)):
            source = tmp / ("source-" + label + ".mp4")
            out = tmp / ("final-" + label + ".mp4")
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                 "testsrc=size=320x180:rate=30:duration=1.2",
                 "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100:duration=%s" % audio_duration,
                 "-c:v", "libx264", "-c:a", "aac", str(source)])
            mux(source, cover, out)
            vd, ad, _ = duration_check(out, 1.8)
            if abs(vd - 1.8) > 0.08 or abs(ad - 1.8) > 0.08:
                raise RuntimeError("SELFTEST FAIL：%s 音频分支总长错误" % label)
        print("FIRST FRAME SELFTEST PASS（短音频 / 等长 / 长音频，输出均为 1.8s）")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="首帧融合并校验音视频时长")
    parser.add_argument("--video")
    parser.add_argument("--cover")
    parser.add_argument("--out")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    try:
        if args.selftest:
            return selftest()
        if not args.video or not args.cover or not args.out:
            raise RuntimeError("需要 --video、--cover、--out")
        return mux(args.video, args.cover, args.out)
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print("FIRST FRAME FAIL：%s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
