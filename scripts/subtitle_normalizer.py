# -*- coding: utf-8 -*-
"""subtitle_normalizer.py v9: 简化版 (不用 jieba, 避免 over-split)
- ASR word-level 直接用
- "的" 完全跳过 (不显示)
- 转折词换行
- 长度 <= 10 字
- 完整词组 (ASR 输出的 word 边界)
"""
import os
import sys
import json
import subprocess
import warnings
warnings.filterwarnings('ignore')
import whisper

WORK = r'C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\tmp\weihuanghou_smoke'

FORBIDDEN_PUNCT = set([
    chr(0xff0c),chr(0x3002),chr(0xff1f),chr(0xff01),
    chr(0x3001),chr(0x3003),chr(0x201c),chr(0x201d),
    chr(0x2018),chr(0x2019),chr(0x2026),chr(0x2014),
    chr(0xff08),chr(0xff09),chr(0x300a),chr(0x300b),
    chr(0x3010),chr(0x3011),chr(0x300e),chr(0x300f),
    chr(0xff5e),chr(0xb7),chr(0x2c),chr(0x2e),
    chr(0x3b),chr(0x3a),chr(0x21),chr(0x3f),
    chr(0x22),chr(0x27),chr(0x28),chr(0x29),
    chr(0x5b),chr(0x5d),chr(0x7b),chr(0x7d),
    chr(0x3c),chr(0x3e),
])
DE = chr(0x7684)
CONNECTORS = ['但是', '然后', '因为', '所以', '如果', '虽然', '可是', '而且', '不过']
MAX_CHARS = 10


def get_audio_duration(audio_path):
    r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', audio_path], capture_output=True, text=True)
    return float(r.stdout.strip())


def normalize_subtitles(audio_wav, script_json, output_srt):
    sys.stdout.reconfigure(encoding='utf-8')

    # 1. ASR word-level
    print('[step1] whisper ASR...', flush=True)
    model = whisper.load_model('base', device='cpu')
    r = model.transcribe(audio_wav, language='zh', word_timestamps=True, verbose=False)
    asr_words = []
    for seg in r['segments']:
        for w in seg.get('words', []):
            t = w.get('word', '').strip()
            if t and t not in FORBIDDEN_PUNCT:
                asr_words.append({'word': t, 'start': round(w['start'], 2), 'end': round(w['end'], 2)})
    a_dur = get_audio_duration(audio_wav)
    print(f'[step1] {len(asr_words)} words from ASR, audio {a_dur:.1f}s', flush=True)

    # 2. 读原文, 清洗标点
    with open(script_json, encoding='utf-8') as f:
        script = json.load(f)
    orig_text = ' '.join(script['hook'])
    for s in script['segments']:
        orig_text += ' ' + s['text']
    orig_text += ' ' + ' '.join(script['ending'])
    orig_chars = [c for c in orig_text if c.strip() and c not in FORBIDDEN_PUNCT]
    print(f'[step2] orig {len(orig_chars)} chars', flush=True)

    # 3. ASR 字 -> orig 字 映射
    asr_chars = []
    for w in asr_words:
        for ch in w['word']:
            if ch.strip() and ch not in FORBIDDEN_PUNCT:
                asr_chars.append({'c': ch, 'start': w['start'], 'end': w['end']})
    
    # 4. 对齐: orig_chars[i] 对应 asr_chars[i]
    aligned = []
    for i, ch in enumerate(orig_chars):
        if i < len(asr_chars):
            aligned.append({'char': ch, 'start': asr_chars[i]['start'], 'end': asr_chars[i]['end']})
        else:
            last_end = asr_chars[-1]['end'] if asr_chars else 0
            aligned.append({'char': ch, 'start': last_end, 'end': last_end})
    print(f'[step3] aligned {len(aligned)} chars', flush=True)

    # 5. 切分: "的"跳过, <= 10 字, 转折词换行
    lines_out = []
    cur_text = ''
    cur_start = None
    cur_end = None
    for item in aligned:
        ch = item['char']
        # "的" 跳过 (虚词)
        if ch == DE:
            continue
        # 转折词
        if cur_text and (cur_text + ch) in CONNECTORS:
            lines_out.append({'text': cur_text, 'start': cur_start, 'end': cur_end})
            cur_text = ch
            cur_start = item['start']
            cur_end = item['end']
            # 转折词立即切分
            lines_out.append({'text': cur_text, 'start': cur_start, 'end': cur_end})
            cur_text = ''
            cur_start = None
            cur_end = None
            continue
        # 长度 > 10 切分
        if cur_text and len(cur_text) + len(ch) > MAX_CHARS:
            lines_out.append({'text': cur_text, 'start': cur_start, 'end': cur_end})
            cur_text = ch
            cur_start = item['start']
            cur_end = item['end']
        else:
            cur_text += ch if not cur_text else ch
            if cur_start is None:
                cur_start = item['start']
            cur_end = item['end']
    if cur_text:
        lines_out.append({'text': cur_text, 'start': cur_start, 'end': cur_end})

    # 6. 强制 entry 时间不重叠
    for i in range(1, len(lines_out)):
        if lines_out[i]['start'] < lines_out[i-1]['end']:
            lines_out[i]['start'] = lines_out[i-1]['end'] + 0.01
        if lines_out[i]['end'] <= lines_out[i]['start']:
            lines_out[i]['end'] = lines_out[i]['start'] + 0.5

    # 7. 校验
    errors = []
    for i, l in enumerate(lines_out):
        if len(l['text']) > 10:
            errors.append(f'line {i+1}: > 10 chars')
        if l['text'].startswith(DE):
            errors.append(f'line {i+1}: starts with de')
        bad = [c for c in l['text'] if c in FORBIDDEN_PUNCT]
        if bad:
            errors.append(f'line {i+1}: punct {bad}')
    if errors:
        print(f'[step4] errors: {len(errors)}')
        for e in errors[:5]:
            print('  ', e)
    else:
        print('[step4] all passed')

    # 8. 输出 SRT
    def to_srt_time(t):
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return f'{h:02d}:{m:02d}:{s:04.1f}'.replace('.', ',')

    srt = ''
    for i, l in enumerate(lines_out, 1):
        srt += f'{i}\n{to_srt_time(l["start"])} --> {to_srt_time(l["end"])}\n{l["text"]}\n\n'
    with open(output_srt, 'w', encoding='utf-8') as f:
        f.write(srt)
    total = lines_out[-1]['end'] if lines_out else 0
    print(f'[step5] SRT: {len(lines_out)} lines, total {total:.1f}s vs {a_dur:.1f}s', flush=True)
    return {'lines': lines_out, 'total': total, 'audio': a_dur}


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('audio_wav')
    p.add_argument('script_json')
    p.add_argument('output_srt')
    args = p.parse_args()
    normalize_subtitles(args.audio_wav, args.script_json, args.output_srt)