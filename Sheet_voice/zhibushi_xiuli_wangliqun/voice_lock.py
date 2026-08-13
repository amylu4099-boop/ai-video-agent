# -*- coding: utf-8 -*-
"""
voice_lock.py: IndexTTS2 调用 + 4 个 monkey-patch + 参数化输出路径

Usage (作为库被调用):
    from voice_lock import synthesize
    synthesize(text="...", output_path="out.wav")

Usage (作为脚本直接调用):
    python voice_lock.py <id_str> <text> <output_path>
"""
import os, sys, types, re
sys.stdout.reconfigure(encoding="utf-8")

def _patch():
    # Monkey-patch 1: tn normalizer
    tn_pkg = types.ModuleType("tn")
    class DummyNorm:
        def __init__(self, **kw): pass
        def normalize(self, text, **kw): return text
        def __call__(self, text): return text
    for mod in ["tn","tn.chinese","tn.english","tn.chinese.normalizer","tn.english.normalizer"]:
        sys.modules[mod] = types.ModuleType(mod)
    sys.modules["tn.chinese.normalizer"].Normalizer = DummyNorm
    sys.modules["tn.english.normalizer"].Normalizer = DummyNorm

    # Monkey-patch 2: torchaudio
    import torchaudio, soundfile as sf, torch
    def sf_load(path, frame_offset=0, num_frames=-1, normalize=True, channels_first=True, **kw):
        data, sr = sf.read(path, dtype="float32", always_2d=True)
        if frame_offset > 0: data = data[frame_offset:]
        if num_frames > 0: data = data[:num_frames]
        wav = torch.from_numpy(data.T)
        if not channels_first: wav = wav.T
        return wav, sr
    def sf_save(path, src, sample_rate, **kw):
        if isinstance(src, torch.Tensor): src = src.cpu().numpy()
        if src.ndim == 2 and src.shape[0] <= 2: src = src.T
        sf.write(path, src, sample_rate)
    torchaudio.load = sf_load
    torchaudio.save = sf_save

    # Monkey-patch 3: GPT2InferenceModel
    from transformers.generation import GenerationMixin
    from indextts.gpt.model import GPT2InferenceModel
    if GenerationMixin not in GPT2InferenceModel.__mro__:
        GPT2InferenceModel.__bases__ = (GPT2InferenceModel.__bases__[0], GenerationMixin) + GPT2InferenceModel.__bases__[1:]

_voice_lock_instance = None

def synthesize(text, output_path, ckpt=None, prompt_wav=None):
    """合成单段音频, 使用 zhibushi_xiuli_wangliqun 声音"""
    global _voice_lock_instance
    _patch()
    if ckpt is None:
        ckpt = r"C:\indextts_models"
    if prompt_wav is None:
        prompt_wav = r"C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent\Sheet_voice\zhibushi_xiuli_wangliqun\prompt.wav"
    if _voice_lock_instance is None:
        print("[voice_lock] init IndexTTS (CPU) ...", flush=True)
        import time
        t0 = time.time()
        from indextts.infer import IndexTTS
        _voice_lock_instance = IndexTTS(cfg_path=ckpt+r"\\config.yaml", model_dir=ckpt, is_fp16=False, device="cpu", use_cuda_kernel=False)
        print(f"[voice_lock] init OK in {time.time()-t0:.1f}s", flush=True)
    print(f"[voice_lock] synthesize {len(text)} chars -> {output_path}", flush=True)
    _voice_lock_instance.infer(audio_prompt=prompt_wav, text=text, output_path=output_path, verbose=False, temperature=0.8, top_p=0.9, top_k=30, repetition_penalty=1.15, num_beams=3, length_penalty=1.0)
    sz = os.path.getsize(output_path) // 1024 if os.path.exists(output_path) else 0
    print(f"[voice_lock] OK {sz}KB", flush=True)
    return output_path

if __name__ == "__main__":
    # 命令行调用: python voice_lock.py <id> <text> <output_path>
    if len(sys.argv) < 4:
        print("Usage: python voice_lock.py <id_str> <text> <output_path>", flush=True)
        sys.exit(1)
    synthesize(text=sys.argv[2], output_path=sys.argv[3])


