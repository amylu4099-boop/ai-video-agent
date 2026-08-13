# -*- coding: utf-8 -*-
"""package_output.py: 标准化打包 v5/v6 产物到桌面出片目录

用法:
  python scripts/package_output.py <project> <title> [options]

示例:
  python scripts/package_output.py qindaimiewang 秦朝灭亡有多惨
  python scripts/package_output.py wunv 中国历史上最传奇的五个女人 --date 2026-08-12
  python scripts/package_output.py guowanying 郭婉莹-民国最后贵族 --style v6
  python scripts/package_output.py xiangfei 末代皇后 --style auto

自动完成:
  1. 创建 <date>_<title> 文件夹
  2. 复制 mp4 (v5 或 v6 命名)
  3. 复制 script.json (从 script_v5b.json / script_v6b.json)
  4. 复制 audio.mp3 (audio_v5b.mp3 / audio_v6b.mp3)
  5. 生成 script.txt (可读纯文本)
  6. 生成 README.md (项目信息 + 风格标注)

v5 vs v6 风格:
  v5: 标准电影感 (photorealistic traditional Chinese painting, dramatic cinematic lighting)
  v6: 纪实类 - 低饱和胶片质感 (low saturation film photography, 1930s-1980s Chinese vintage)
  auto: 根据 title 关键词自动检测

输出位置: 桌面/二创出片/<date>_<title>/
"""
import argparse
import os
import json
import shutil
import datetime
import re


# v6 关键词 (纪实类主题)
V6_KEYWORDS = [
    # 朝代/历史时期
    '民国', '清朝', '明代', '元代', '宋代', '唐代', '汉代', '秦代', '先秦',
    '近代', '现代', '文革', '抗战', '解放', '建国',
    # 题材
    '纪实', '传记', '历史', '真实', '传奇', '贵族', '千金', '少爷',
    '皇后', '妃子', '贵妃', '太后', '皇帝', '末代', '宫女', '太监',
    '永安', '百货', '老上海', '十里洋场', '外滩', '租界',
    '古建筑', '寺庙', '皇宫', '故宫', '长城', '颐和园', '圆明园',
    '黄包车', '旗袍', '中山装', '长衫', '民国老',
    # 描述
    '老照片', '胶片', '复古', '回忆', '见证', '变迁',
    '百岁', '长寿', '清末', '民国风', '上世纪',
    # 具体人物类型
    '王立群', '百家讲坛', '纪实文学',
]

# v5 关键词 (虚构/科幻/奇幻)
V5_KEYWORDS = [
    '科幻', '奇幻', '动画', '动漫', '游戏', '虚构',
    '短剧', '同人', '二次元', '穿越', '重生',
]


def detect_style(title: str) -> str:
    """根据 title 关键词自动检测风格
    返回: 'v5' 或 'v6'
    """
    t = title.lower()
    v6_score = sum(1 for kw in V6_KEYWORDS if kw in t or kw.lower() in t)
    v5_score = sum(1 for kw in V5_KEYWORDS if kw in t or kw.lower() in t)
    if v6_score > 0 and v6_score > v5_score:
        return 'v6'
    return 'v5'


def get_style_description(style: str) -> str:
    if style == 'v6':
        return '低饱和胶片质感 (1930s-1980s Chinese vintage film photography, desaturated warm tones, film grain, nostalgic atmosphere)'
    return '标准电影感 (photorealistic traditional Chinese painting, dramatic cinematic lighting, vibrant colors)'


def main():
    parser = argparse.ArgumentParser(
        description='打包 v5/v6 项目到桌面出片目录 (日期_标题/)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='示例见 docstring'
    )
    parser.add_argument('project', help='项目名 (拼音, 如 qindaimiewang)')
    parser.add_argument('title', help='视频标题 (中文, 用于文件夹名)')
    parser.add_argument('--work', default=None, help='工作目录 (默认 tmp/<project>_smoke)')
    parser.add_argument('--date', default=None, help='日期 YYYY-MM-DD (默认今天)')
    parser.add_argument('--desk', default='C:\\Users\\Michael\\Desktop\\二创出片',
                        help='桌面出片根目录')
    parser.add_argument('--mp4', default=None, help='mp4 文件名 (默认 <project>_<style>_<date>_01.mp4)')
    parser.add_argument('--audio', default=None, help='audio 源文件名 (默认 audio_<style>b.mp3)')
    parser.add_argument('--script', default=None, help='script 源文件名 (默认 script_<style>b.json)')
    parser.add_argument('--style', default='auto', choices=['auto', 'v5', 'v6'],
                        help='风格: v5 (标准) / v6 (纪实胶片) / auto (按 title 关键词检测)')
    parser.add_argument('--branch', default='codex/v5-guoshengtong', help='Git 分支')
    args = parser.parse_args()

    today = args.date or datetime.date.today().strftime('%Y-%m-%d')
    repo_root = 'C:\\Users\\Michael\\Desktop\\AI视频生成agent\\AI视频生成Agent'
    work_dir = args.work or os.path.join(repo_root, 'tmp', f'{args.project}_smoke')

    # 风格检测
    style = args.style
    if style == 'auto':
        style = detect_style(args.title)
        print(f'自动检测风格: {style} (标题: {args.title})')

    # 文件名
    mp4_name = args.mp4 or f'{args.project}_{style}_{today}_01.mp4'
    audio_name = args.audio or f'audio_{style}b.mp3'
    script_name = args.script or f'script_{style}b.json'

    out_dir = os.path.join(args.desk, f'{today}_{args.title}')

    src_mp4 = os.path.join(args.desk, mp4_name)
    src_script = os.path.join(work_dir, script_name)
    src_audio = os.path.join(work_dir, audio_name)

    # 校验
    missing = []
    if not os.path.exists(src_mp4):
        alt = os.path.join(work_dir, mp4_name)
        if os.path.exists(alt):
            src_mp4 = alt
        else:
            missing.append('  mp4: ' + src_mp4 + ' (或 ' + alt + ')')
    if not os.path.exists(src_script):
        # 尝试 v5/v6 备选
        for s in ['v5b', 'v6b']:
            alt = os.path.join(work_dir, f'script_{s}.json')
            if os.path.exists(alt):
                src_script = alt
                script_name = f'script_{s}.json'
                break
        else:
            missing.append('  script: ' + src_script)
    if not os.path.exists(src_audio):
        for s in ['v5b', 'v6b']:
            alt = os.path.join(work_dir, f'audio_{s}.mp3')
            if os.path.exists(alt):
                src_audio = alt
                audio_name = f'audio_{s}.mp3'
                break
        else:
            missing.append('  audio: ' + src_audio)

    if missing:
        print('缺少源文件:')
        for m in missing:
            print(m)
        return 1

    # 清理目标
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)

    # 1. mp4
    shutil.copy(src_mp4, os.path.join(out_dir, mp4_name))

    # 2. script.json
    shutil.copy(src_script, os.path.join(out_dir, 'script.json'))

    # 3. audio.mp3
    shutil.copy(src_audio, os.path.join(out_dir, 'audio.mp3'))

    # 4. script.txt
    with open(os.path.join(out_dir, 'script.json'), encoding='utf-8') as f:
        data = json.load(f)
    parts = list(data['hook'])
    for s in data['segments']:
        parts.append(s['text'])
    parts.extend(data['ending'])
    with open(os.path.join(out_dir, 'script.txt'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(parts))

    # 5. README.md (含 v5/v6 风格)
    n_hook = len(data['hook'])
    n_seg = len(data['segments'])
    n_end = len(data['ending'])
    n_total = n_hook + n_seg + n_end
    total_chars = sum(len(s) for s in data['hook']) + sum(len(s['text']) for s in data['segments']) + sum(len(s) for s in data['ending'])

    style_desc = get_style_description(style)
    style_badge = 'v6 纪实类' if style == 'v6' else 'v5 标准'

    readme = f'''# {today}_{args.title}

## 风格: {style_badge}

> {style_desc}

## 目录内容

| 文件 | 说明 |
|------|------|
| `{mp4_name}` | 成品视频 (1080x1920, 30fps, h264/aac) |
| `script.json` | 文案结构 (hook + segments + ending) |
| `script.txt` | 纯文本文案 (直接可读) |
| `audio.mp3` | 配音 (edge-tts 云扬 rate=-5%) |
| `README.md` | 本文件 |

## 项目信息

- **日期**: {today}
- **项目**: `{args.project}`
- **主题**: {args.title}
- **总字数**: {total_chars} 字
- **段数**: hook {n_hook} + segments {n_seg} + ending {n_end} = {n_total}
- **声纹**: zh-CN-YunyangNeural (edge-tts, rate=-5%)
- **配图风格**: **{style}** ({style_desc[:60]}...)
- **Git 分支**: {args.branch}

## 工作流

1. **Step 1-3**: 接收任务 + 资源就绪 + ASR 拉片
2. **Step 4**: 反向提案 (主轴=慰藉, 历史事实)
3. **Step 5-6**: 全本脚本生成 (MiniMax-Text-01, max_tokens=16000)
4. **Step 7**: 4 红线自检
5. **Step 8**: edge-tts 配音 (rate=-5%)
6. **Step 9**: MiniMax image-01 生图 ({"v6 风格: 低饱和胶片 + 民国色调" if style == "v6" else "v5 风格: 标准电影感"})
7. **Step 10**: PIL resize 1080x1920 + ffmpeg 帧合成
8. **Step 11-12**: 总评 + 归档 + git commit

## 关联脚本

- `scripts/{args.project}_v5b.py` 或 `v6b.py` - LLM 全本生成
- `scripts/{args.project}_v5c.py` 或 `v6c.py` - AI 生图 + ffmpeg 合成
- `tmp/{args.project}_smoke/` - 临时工作目录

## 重新生成

```bash
# 重新跑生成 (v5 或 v6)
python scripts/{args.project}_{style}b.py
python scripts/{args.project}_{style}c.py

# 重新打包到桌面
python scripts/package_output.py {args.project} {args.title} --style {style}
```
'''
    with open(os.path.join(out_dir, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(readme)

    print('打包完成: ' + today + '_' + args.title)
    print('   风格: ' + style_badge)
    print('   ' + out_dir)
    for f in sorted(os.listdir(out_dir)):
        size = os.path.getsize(os.path.join(out_dir, f))
        print('   ' + f + ': ' + '{:,}'.format(size) + ' bytes')
    return 0


if __name__ == '__main__':
    exit(main())