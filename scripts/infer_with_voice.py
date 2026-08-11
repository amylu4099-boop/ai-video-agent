# -*- coding: utf-8 -*-
"""
一键用项目声音合成语音
Usage:
    python scripts/infer_with_voice.py --voice=zhibushi_xiuli_wangliqun --text="你的文案" --output=output.wav
    python scripts/infer_with_voice.py --voice=zhibushi_xiuli_wangliqun --text="长文案..." --output=seg.wav --max_chars=50
"""
import os, sys, argparse, subprocess, re, importlib.util
sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(SCRIPT_DIR)

VOICES = {
    "zhibushi_xiuli_wangliqun": {
        "name_zh": "闭嘴是修行-王立群",
        "prompt_wav": os.path.join(PROJ_DIR, "Sheet_voice", "zhibushi_xiuli_wangliqun", "prompt.wav"),
        "engine_script": os.path.join(PROJ_DIR, "Sheet_voice", "zhibushi_xiuli_wangliqun", "voice_lock.py"),
    },
}

def load_voice_lock(engine_script):
    spec = importlib.util.spec_from_file_location("voice_lock", engine_script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def split_long(t, max_chars=50):
    if len(t) <= max_chars:
        return [t]
    parts = re.split(r"([,。!?,;])", t)
    out, cur = [], ""
    for p in parts:
        if not p: continue
        if p in ",。!?,;":
            cur += p
            if cur: out.append(cur); cur = ""
        else:
            if len(cur) + len(p) <= max_chars:
                cur += p
            else:
                if cur: out.append(cur); cur = p
    if cur: out.append(cur)
    final = []
    for o in out:
        if len(o) <= max_chars:
            final.append(o)
        else:
            for i in range(0, len(o), max_chars):
                final.append(o[i:i+max_chars])
    return final

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--voice", required=True, choices=VOICES.keys())
    p.add_argument("--text", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--max_chars", type=int, default=50)
    args = p.parse_args()

    v = VOICES[args.voice]
    if not os.path.exists(v["prompt_wav"]):
        print(f"[voice] ERR: prompt.wav not found: {v['prompt_wav']}"); sys.exit(1)
    if not os.path.exists(v["engine_script"]):
        print(f"[voice] ERR: voice_lock.py not found: {v['engine_script']}"); sys.exit(1)

    subs = split_long(args.text, args.max_chars)
    print(f"[voice:{args.voice}] split into {len(subs)} sub-segment(s) (max={args.max_chars}c)", flush=True)

    voice_lock = load_voice_lock(v["engine_script"])

    out_dir = os.path.dirname(os.path.abspath(args.output)) or "."
    os.makedirs(out_dir, exist_ok=True)
    tmp_wavs = []
    for i, s in enumerate(subs):
        sub_out = os.path.join(out_dir, f".voice_seg_{i:03d}.wav")
        try:
            voice_lock.synthesize(text=s, output_path=sub_out)
            if os.path.exists(sub_out) and os.path.getsize(sub_out) > 10000:
                tmp_wavs.append(sub_out)
            else:
                print(f"[voice] WARN: sub {i} produced no output", flush=True)
        except Exception as e:
            print(f"[voice] ERR sub {i}: {type(e).__name__}: {e}", flush=True)

    if not tmp_wavs:
        print("[voice] no output, FAIL", flush=True); sys.exit(1)
    if len(tmp_wavs) == 1:
        import shutil
        shutil.copy(tmp_wavs[0], args.output)
    else:
        cl = os.path.join(out_dir, ".voice_concat.txt")
        with open(cl, "w", encoding="utf-8") as f:
            for w in tmp_wavs:
                f.write("file '"'"'" + w + "'"'"'\n")
        r = subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",cl,"-c","copy",args.output], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"[voice] ffmpeg concat ERR: {r.stderr[-300:]}", flush=True); sys.exit(1)
    print(f"[voice:{args.voice}] DONE -> {args.output} ({os.path.getsize(args.output)//1024}KB, {len(subs)} sub-segments merged)", flush=True)

if __name__ == "__main__":
    main()
