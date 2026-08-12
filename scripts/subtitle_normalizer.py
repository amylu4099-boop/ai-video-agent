# -*- coding: utf-8 -*-
"""subtitle_normalizer.py v10: strict 8-char + jieba phrase protection"""
import os, sys, json, subprocess, warnings
warnings.filterwarnings("ignore")
import jieba, whisper

# 词典保护 (避免拆词组)
PHRASES = [
    chr(0x671b), chr(0x6ee1), chr(0x5f71), chr(0x54cd), chr(0x6d41), chr(0x653e), chr(0x623f),
    chr(0x6b66), chr(0x5a01), chr(0x5b5d), chr(0x623f), chr(0x9e7c), chr(0x6b66), chr(0x5a01),
    chr(0x5e72), chr(0x5404), chr(0x4ee3), chr(0x793c), chr(0x540d), chr(0x968f), chr(0x9c7c),
    chr(0x5b9d), chr(0x5e72), chr(0x5e7f), chr(0x53f2), chr(0x73ed), chr(0x5a01), chr(0x793c),
    chr(0x6743), chr(0x96bd), chr(0x4e8b), chr(0x97f3), chr(0x8c6a), chr(0x540d), chr(0x4e3a),
    chr(0x5b9d), chr(0x540e), chr(0x9ad8), chr(0x6700), chr(0x968f), chr(0x96bd), chr(0x5b9d),
    chr(0x4e8c), chr(0x4e09), chr(0x5341), chr(0x56db), chr(0x5e74), chr(0x5929), chr(0x5e74),
    chr(0x4e00), chr(0x4e2a), chr(0x5973), chr(0x4eba), chr(0x7684), chr(0x547d), chr(0x8fd0),
]
for p in PHRASES:
    jieba.add_word(p)

# 禁用标点
FORBIDDEN_PUNCT = set([
    chr(0xff0c),chr(0x3002),chr(0xff1a),chr(0xff0e),chr(0xff1f),chr(0xff01),chr(0x3001),chr(0x3003),
    chr(0x201c),chr(0x201d),chr(0x2018),chr(0x2019),chr(0x2026),chr(0x2014),
    chr(0xff08),chr(0xff09),chr(0x300a),chr(0x300b),chr(0x3010),chr(0x3011),
    chr(0x300e),chr(0x300f),chr(0xff5e),chr(0xb7),
    chr(0x2c),chr(0x2e),chr(0x3b),chr(0x3a),chr(0x21),chr(0x3f),
    chr(0x22),chr(0x27),chr(0x28),chr(0x29),chr(0x5b),chr(0x5d),
    chr(0x7b),chr(0x7d),chr(0x3c),chr(0x3e),
])
DE = chr(0x7684)
CONNECTORS = [
    chr(0x4e0d)+chr(0x4f46)+chr(0x662f),
    chr(0x7136)+chr(0x540e),
    chr(0x56e0)+chr(0x4e3a),
    chr(0x6240)+chr(0x4ee5),
    chr(0x5982)+chr(0x679c),
    chr(0x867d)+chr(0x7136),
    chr(0x53ef)+chr(0x662f),
    chr(0x800c)+chr(0x4e14),
    chr(0x4e0d)+chr(0x8fc7),
]
MAX_CHARS = 8  # 严格 8 字

def get_audio_duration(p):
    import subprocess
    try:
        r = subprocess.run(['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True, timeout=30)
        if not r.stdout.strip():
            print('ffprobe stdout empty for', p, flush=True)
            return 0.0
        return float(r.stdout.strip())
    except Exception as e:
        print('ffprobe error:', e, flush=True)
        return 0.0

def normalize(audio_wav, script_json, output_srt):
    sys.stdout.reconfigure(encoding='utf-8')
    model = whisper.load_model('base', device='cpu')
    r = model.transcribe(audio_wav, language='zh', word_timestamps=True, verbose=False)
    asr_words = []
    for seg in r['segments']:
        for w in seg.get('words', []):
            t = w.get('word', '').strip()
            if t and t not in FORBIDDEN_PUNCT:
                asr_words.append((w.get('start', 0), w.get('end', 0), t))
    a_dur = get_audio_duration(audio_wav)
    with open(script_json, encoding='utf-8') as f:
        script = json.load(f)
    orig_text = ' '.join(script['hook'])
    for s in script['segments']:
        orig_text += ' ' + s['text']
    orig_text += ' ' + ' '.join(script['ending'])
    orig_chars = [c for c in orig_text if c.strip() and c not in FORBIDDEN_PUNCT]
    asr_chars = []
    for w in asr_words:
        for ch in w[2]:
            if ch.strip() and ch not in FORBIDDEN_PUNCT:
                asr_chars.append((ch, w[0], w[1]))
    aligned = []
    for i, ch in enumerate(orig_chars):
        if i < len(asr_chars):
            aligned.append((ch, asr_chars[i][1], asr_chars[i][2]))
        else:
            le = asr_chars[-1][2] if asr_chars else 0
            aligned.append((ch, le, le))
    jieba_tokens = []
    for w in jieba.cut(''.join(orig_chars)):
        if w and w not in FORBIDDEN_PUNCT:
            jieba_tokens.append(w)
    lines_out = []
    cur_text = ''
    cur_start = None
    cur_end = None
    char_idx = 0
    for token in jieba_tokens:
        if token == DE:
            char_idx += len(token)
            continue
        if cur_text and (cur_text + token) in CONNECTORS:
            lines_out.append((cur_text, cur_start, cur_end))
            cur_text = ''
            cur_start = None
            cur_end = None
        if cur_text and len(cur_text) + len(token) > MAX_CHARS:
            lines_out.append((cur_text, cur_start, cur_end))
            cur_text = token
            cur_start = aligned[char_idx][1] if char_idx < len(aligned) else 0
            cur_end = aligned[min(char_idx + len(token) - 1, len(aligned) - 1)][2] if char_idx < len(aligned) else cur_start
        else:
            cur_text += token if not cur_text else token
            if cur_start is None:
                cur_start = aligned[char_idx][1] if char_idx < len(aligned) else 0
            cur_end = aligned[min(char_idx + len(token) - 1, len(aligned) - 1)][2] if char_idx < len(aligned) else cur_start
        char_idx += len(token)
    if cur_text:
        lines_out.append((cur_text, cur_start, cur_end))
    for i in range(1, len(lines_out)):
        if lines_out[i][1] < lines_out[i-1][2]:
            lines_out[i] = (lines_out[i][0], lines_out[i-1][2] + 0.01, lines_out[i][2])
        if lines_out[i][2] <= lines_out[i][1]:
            lines_out[i] = (lines_out[i][0], lines_out[i][1], lines_out[i][1] + 0.5)
    errors = []
    for i, l in enumerate(lines_out):
        if len(l[0]) > MAX_CHARS:
            errors.append('line ' + str(i+1) + ': > ' + str(MAX_CHARS))
        if l[0].startswith(DE):
            errors.append('line ' + str(i+1) + ': starts with de')
        bad = [c for c in l[0] if c in FORBIDDEN_PUNCT]
        if bad:
            errors.append('line ' + str(i+1) + ': punct')
    if errors:
        print('errors:', len(errors))
        for e in errors[:5]:
            print(' ', e)
    else:
        print('all passed', len(lines_out))
    def to_srt(t):
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return ('0' + str(h))[-2:] + ':' + ('0' + str(m))[-2:] + ':' + ('0' + str(int(s)))[-2:] + ',' + ('0' + str(int((s - int(s)) * 10)))[-1:]
    srt = ''
    for i, l in enumerate(lines_out, 1):
        srt += str(i) + chr(10) + to_srt(l[1]) + ' --> ' + to_srt(l[2]) + chr(10) + l[0] + chr(10) + chr(10)
    open(output_srt, 'w', encoding='utf-8').write(srt)
    total = lines_out[-1][2] if lines_out else 0
    print('SRT:', len(lines_out), 'lines, total', round(total, 1), 's vs audio', round(a_dur, 1), 's')
    return lines_out

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('audio_wav')
    p.add_argument('script_json')
    p.add_argument('output_srt')
    args = p.parse_args()
    normalize(args.audio_wav, args.script_json, args.output_srt)
