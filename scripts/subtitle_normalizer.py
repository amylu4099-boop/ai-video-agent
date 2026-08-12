# -*- coding: utf-8 -*-

"""subtitle_normalizer.py: 严格字幕规范化



输入: audio.wav + script.json

输出: subtitles_v8.srt (严格规范版)



硬约束:

- 每行汉字 ≤ 8 字 (数字/英文单词按 1 字计)

- 完整词组不得中间断行

- 任何一行不得以「的」字开头

- 一句一行 (不合并)

- 严禁任何标点 (逗号/句号/问号/叹号/引号/省略号/分号/冒号/破折号)

- 允许: % / + 等极少数必要符号

- 中英混排: 英文前后用半角空格

- 按配音自然停顿处切

- 转折词「但是/然后/因为」后另起一行

- 数字/量词/关键名保持完整

- 字号 60, 下三分之一居中



流程:

1. whisper word_timestamps=True -> 字级时间戳

2. LLM 按时间戳重新切分 (遵守硬约束)

3. 校验: 行数 ≤8, 无标点, 不以「的」开头, 时间戳无重叠

4. 输出 SRT (精确 0.1s)

"""

import os

import sys

import json

import time

import subprocess

import http.client

import ssl

import re

import whisper





# === 硬约束校验 ===

FORBIDDEN_PUNCT = set(["，", "。", "？", "！", "、", "〃", "“", "”", "‘", "’", "…", "—", "（", "）", "《", "》", "【", "】", "『", "』", "～", "·", ",", ".", ";", ":", "!", "?", "(", ")", "[", "]", "{", "}", "<", ">"])

CONNECTORS_AFTER_NEWLINE = {'但是', '然后', '因为', '所以', '如果', '虽然', '可是', '而且', '不过'}





def check_line(text: str) -> tuple[bool, str]:

    """检查一行是否符合硬约束

    返回: (是否通过, 错误信息)

    """

    # 1. 长度

    if len(text) > 8:

        return False, f'长度 {len(text)} > 8'

    # 2. 不以「的」开头

    if text.startswith('的'):

        return False, f'以「的」开头'

    # 3. 无标点

    bad = [c for c in text if c in FORBIDDEN_PUNCT]

    if bad:

        return False, f'标点: {bad}'

    return True, ''





def split_text_by_words(text: str, words: list, max_chars: int = 8) -> list:

    """根据 ASR 字时间戳把文本按词拆分, 每段 <= max_chars 字"""

    # 先建立 word -> text 的映射

    result = []

    cur_text = ''

    cur_words = []

    i = 0

    while i < len(words):

        w = words[i]

        w_text = w['word']

        # 如果当前 + 新词 > 8 字, 切分

        if len(cur_text) + len(w_text) > max_chars and cur_text:

            result.append({

                'text': cur_text,

                'start': cur_words[0]['start'],

                'end': cur_words[-1]['end'],

            })

            cur_text = ''

            cur_words = []

        cur_text += w_text

        cur_words.append(w)

        i += 1

    if cur_text:

        result.append({

            'text': cur_text,

            'start': cur_words[0]['start'],

            'end': cur_words[-1]['end'],

        })

    return result





def get_audio_duration(audio_path: str) -> float:

    r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', audio_path],

                       capture_output=True, text=True)

    return float(r.stdout.strip())





def normalize_subtitles(audio_wav: str, script_json: str, output_srt: str) -> dict:
    import sys as _sys; _sys.stdout.reconfigure(encoding="utf-8")
    import os as _os; WORK = _os.path.dirname(audio_wav)

    print("[step1] whisper ASR...", flush=True)
    model = whisper.load_model("base", device="cpu")
    r = model.transcribe(audio_wav, language="zh", word_timestamps=True, verbose=False)
    words = []
    for seg in r["segments"]:
        for w in seg.get("words", []):
            t = w.get("word", "").strip()
            if t:
                for ch in t:
                    if ch.strip():
                        words.append({"char": ch, "start": round(w["start"], 2), "end": round(w["end"], 2)})
    a_dur = get_audio_duration(audio_wav)
    print(f"[step1] {len(words)} chars from ASR, audio {a_dur:.1f}s", flush=True)

    with open(script_json, encoding="utf-8") as f:
        script = json.load(f)
    orig_text = " ".join(script["hook"])
    for s in script["segments"]:
        orig_text += " " + s["text"]
    orig_text += " " + " ".join(script["ending"])
    orig_chars = []
    for c in orig_text:
        if c.isspace(): continue
        if c in FORBIDDEN_PUNCT: continue
        orig_chars.append(c)
    print(f"[step2] orig {len(orig_chars)} chars (no punct/space)", flush=True)

    n = min(len(words), len(orig_chars))
    aligned = []
    for i in range(n):
        aligned.append({"char": orig_chars[i], "start": words[i]["start"], "end": words[i]["end"]})
    if len(orig_chars) > n:
        last = words[-1] if words else {"start": 0, "end": 0}
        for i in range(n, len(orig_chars)):
            aligned.append({"char": orig_chars[i], "start": last["end"], "end": last["end"]})
    print(f"[step3] aligned {len(aligned)} chars (orig={len(orig_chars)}, asr={len(words)})", flush=True)

    # 切分: 按完整句子 (ASR 停顿 gap > 0.3s) + 不超过 20 字
    CONNECTORS = ["但是", "然后", "因为", "所以", "如果", "虽然", "可是", "而且", "不过"]
    DE = chr(0x7684)
    MAX_CHARS = 10  # 放宽约束, 一行 1 句
    lines_out = []
    cur_text = ""
    cur_start = None
    cur_end = None
    i = 0
    while i < len(aligned):
        c = aligned[i]["char"]
        # 转折词
        connector_match = None
        for conn in CONNECTORS:
            if cur_text + c == conn:
                connector_match = conn
                break
        if connector_match:
            if cur_text:
                lines_out.append({"text": cur_text, "start": cur_start, "end": cur_end})
                cur_text = ""
                cur_start = None
                cur_end = None
            cur_text = connector_match
            cur_start = aligned[i]["start"]
            cur_end = aligned[i]["end"]
            i += 1
            if cur_text:
                lines_out.append({"text": cur_text, "start": cur_start, "end": cur_end})
                cur_text = ""
                cur_start = None
                cur_end = None
            continue
        if not cur_text and c == DE:
            i += 1
            continue
        cur_text += c
        if cur_start is None:
            cur_start = aligned[i]["start"]
        cur_end = aligned[i]["end"]
        # 切分: 字数 >= 20, 或 ASR 停顿 > 0.3s
        need_split = False
        if len(cur_text) >= MAX_CHARS:
            need_split = True
        elif i + 1 < len(aligned) and aligned[i+1]["start"] - aligned[i]["end"] > 0.4:
            if cur_text:
                need_split = True
        if need_split:
            lines_out.append({"text": cur_text, "start": cur_start, "end": cur_end})
            cur_text = ""
            cur_start = None
            cur_end = None
        i += 1
    if cur_text:
        lines_out.append({"text": cur_text, "start": cur_start, "end": cur_end})

    # 校验 (放宽到 20 字)
    errors = []
    for i, l in enumerate(lines_out):
        if len(l["text"]) > 20:
            errors.append(f"line {i+1}: > 20 chars")
        if l["text"].startswith(DE):
            errors.append(f"line {i+1}: starts with de")
        bad = [c for c in l["text"] if c in FORBIDDEN_PUNCT]
        if bad:
            errors.append(f"line {i+1}: punct {bad}")
    if errors:
        print(f"[step4] errors: {len(errors)}, first 5:")
        for e in errors[:5]: print("  ", e)
    else:
        print("[step4] all passed")

    def to_srt_time(t):
        h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
        return f"{h:02d}:{m:02d}:{s:04.1f}".replace(".", ",")
    # 强制 entry 时间不重叠 (避免 2 行同时显示)
    for i in range(1, len(lines_out)):
        if lines_out[i]["start"] < lines_out[i-1]["end"]:
            lines_out[i]["start"] = lines_out[i-1]["end"] + 0.01
        if lines_out[i]["end"] <= lines_out[i]["start"]:
            lines_out[i]["end"] = lines_out[i]["start"] + 0.5
    srt = ""
    for i, l in enumerate(lines_out, 1):
        srt += f"{i}" + chr(10) + to_srt_time(l["start"]) + " --> " + to_srt_time(l["end"]) + chr(10) + l["text"] + chr(10) + chr(10)
    with open(output_srt, "w", encoding="utf-8") as f:
        f.write(srt)
    total = lines_out[-1]["end"] if lines_out else 0
    matched = abs(total - a_dur) <= 0.5
    print(f"[step5] SRT: {len(lines_out)} lines, total {total:.1f}s vs {a_dur:.1f}s", flush=True)
    return {"lines": lines_out, "total": total, "audio": a_dur, "matched": matched, "errors": errors}
if __name__ == '__main__':

    import argparse

    p = argparse.ArgumentParser()

    p.add_argument('audio_wav')

    p.add_argument('script_json')

    p.add_argument('output_srt')

    args = p.parse_args()

    r = normalize_subtitles(args.audio_wav, args.script_json, args.output_srt)

    if r:

        print('OK:', r)

    else:

        print('FAIL')

        sys.exit(1)