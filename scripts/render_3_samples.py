# -*- coding: utf-8 -*-
"""render_3_samples.py: 用声音锁合成 3 个短 sample, 每个 ~50 字 (hook 4 句)"""
import os, sys, json, glob, importlib.util
sys.stdout.reconfigure(encoding="utf-8")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(SCRIPT_DIR)
ENGINE = os.path.join(PROJ_DIR, "Sheet_voice", "zhibushi_xiuli_wangliqun", "voice_lock.py")
TMP = os.path.join(PROJ_DIR, "tmp", "zuibishixiuli_smoke")
SAMPLES_DIR = os.path.join(PROJ_DIR, "Sheet_voice", "zhibushi_xiuli_wangliqun", "samples")
os.makedirs(SAMPLES_DIR, exist_ok=True)

spec = importlib.util.spec_from_file_location("voice_lock", ENGINE)
voice_lock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice_lock)

files = sorted(glob.glob(os.path.join(TMP, "sample_sample_*.json")))
print(f"found {len(files)} sample files", flush=True)
for fp in files:
    j = json.load(open(fp, encoding="utf-8"))
    text = " ".join(j["hook"])
    name = os.path.basename(fp).replace(".json", "")
    out = os.path.join(SAMPLES_DIR, name + ".wav")
    print(f"=== {name} ({len(text)} chars) ===", flush=True)
    try:
        voice_lock.synthesize(text=text, output_path=out)
        sz = os.path.getsize(out) // 1024
        print(f"  -> {out} ({sz} KB)", flush=True)
    except Exception as e:
        print(f"  ERR: {e}", flush=True)
print("=== DONE ===", flush=True)
