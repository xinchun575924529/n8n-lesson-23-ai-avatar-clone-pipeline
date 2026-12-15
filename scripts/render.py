# -*- coding: utf-8 -*-
"""合成：静帧背景(PIL) + edge-tts 音频 + ASS 字幕 -> 1080x1920 竖版口播样片
用法: python render.py --params params.json
params.json 由 n8n「合成参数」Code 节点产出，含 script/frame/audio/out 等字段
"""
import sys, io, os, json, subprocess, math, time
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
FFMPEG = os.environ.get('FFMPEG', r'C:\tools\ffmpeg\bin\ffmpeg.exe')
FONTS_DIR = os.environ.get('FONTS_DIR', 'C:/Windows/Fonts')
FONTS_ESC = FONTS_DIR.replace('\\', '/').replace(':', '\\:')
FONT = os.environ.get('FONT', FONTS_DIR + '/msyh.ttc')
FONT_BD = os.environ.get('FONT_BD', FONTS_DIR + '/msyhbd.ttc')


def ffprobe_duration(path):
    p = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            hms = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = hms.split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def build_background(frame, out_png, W, H, title, badge):
    base = Image.open(frame).convert('RGB')
    # 铺满 + 高斯模糊 + 压暗
    r = max(W / base.width, H / base.height)
    bg = base.resize((int(base.width * r) + 1, int(base.height * r) + 1), Image.LANCZOS)
    left = (bg.width - W) // 2
    top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(26))
    bg = Image.eval(bg, lambda v: int(v * 0.42))

    # 上下渐变（底部更暗，保证字幕可读）
    grad = Image.new('L', (1, H))
    for y in range(H):
        t = y / H
        grad.putpixel((0, y), int(150 * (t ** 1.4)))
    black = Image.new('RGB', (W, H), (4, 6, 12))
    bg = Image.composite(black, bg, grad.resize((W, H)))

    d = ImageDraw.Draw(bg, 'RGBA')
    # 顶部品牌条
    f_badge = ImageFont.truetype(FONT_BD, 38)
    d.rounded_rectangle([60, 88, 60 + 520, 88 + 82], radius=41, fill=(255, 255, 255, 22), outline=(255, 255, 255, 55), width=2)
    d.text((96, 106), badge, font=f_badge, fill=(235, 240, 250, 235))

    # 头像圆环（数字人占位）
    cx, cy, R = W // 2, 640, 250
    for i in range(R + 26, R - 2, -1):
        t = (i - R) / 26.0
        a = int(150 * (1 - t)) + 20
        col = (90 + int(70 * (1 - t)), 170, 255, a)
        d.ellipse([cx - i, cy - i, cx + i, cy + i], outline=col, width=2)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(18, 24, 38, 255))
    # 人形剪影
    d.ellipse([cx - 66, cy - 128, cx + 66, cy + 4], fill=(150, 178, 214, 255))
    d.pieslice([cx - 132, cy + 22, cx + 132, cy + 286], start=180, end=360, fill=(150, 178, 214, 255))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(120, 200, 255, 210), width=5)
    # 「AI」角标
    f_ai = ImageFont.truetype(FONT_BD, 34)
    d.ellipse([cx + 150, cy + 150, cx + 232, cy + 232], fill=(255, 92, 92, 235))
    d.text((cx + 166, cy + 172), 'AI', font=f_ai, fill=(255, 255, 255, 255))

    # 主播名
    f_name = ImageFont.truetype(FONT_BD, 52)
    name = 'AI 主播 · 小匠'
    tw = d.textlength(name, font=f_name)
    d.text((cx - tw / 2, cy + R + 46), name, font=f_name, fill=(240, 245, 252, 240))
    f_sub = ImageFont.truetype(FONT, 34)
    tag = '（数字人占位 · 接火山/可灵 API 即替换）'
    tw2 = d.textlength(tag, font=f_sub)
    d.text((cx - tw2 / 2, cy + R + 112), tag, font=f_sub, fill=(190, 205, 225, 200))

    # 底部 AI 声明水印
    f_wm = ImageFont.truetype(FONT, 30)
    wm = '内容由 AI 生成'
    tw3 = d.textlength(wm, font=f_wm)
    d.text((W - tw3 - 52, H - 78), wm, font=f_wm, fill=(255, 255, 255, 150))

    bg.save(out_png, 'PNG')
    return out_png


def ass_time(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return '%d:%02d:%05.2f' % (h, m, s)


def build_ass(lines, total, out_ass, W, H, font_size, margin_v):
    total_chars = sum(max(1, len(x)) for x in lines) or 1
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: %d
PlayResY: %d
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,%d,&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,-1,0,0,0,100,100,0,0,1,%d,1,2,60,60,%d,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" % (W, H, font_size, max(2, font_size // 24), margin_v)
    t = 0.6  # 开头留 0.6s
    body = []
    avail = max(1.0, total - t - 0.3)
    for ln in lines:
        dur = avail * (max(1, len(ln)) / total_chars)
        body.append("Dialogue: 0,%s,%s,Main,,0,0,0,,{\\fad(120,120)}%s" % (ass_time(t), ass_time(t + dur), ln))
        t += dur
    io.open(out_ass, 'w', encoding='utf-8-sig').write(head + "\n".join(body) + "\n")
    return out_ass


def main():
    args = sys.argv[1:]
    params = {}
    if args and args[0] == '--params':
        params = json.load(io.open(args[1], encoding='utf-8'))
    script = json.load(io.open(params['script_file'], encoding='utf-8'))
    W, H = params.get('width', 1080), params.get('height', 1920)
    font_size = params.get('font_size', 78)
    margin_v = params.get('margin_v', 300)
    work = params.get('work_dir') or os.path.dirname(params['script_file'])
    os.makedirs(work, exist_ok=True)

    lines = script.get('subtitle_lines') or script.get('voiceover') or []
    audio = params['audio']
    dur = params.get('audio_duration') or ffprobe_duration(audio)
    bg = build_background(params['frame'], os.path.join(work, 'bg.png'), W, H,
                          script.get('title', ''), params.get('badge', 'AI 数字人 · 仿拍克隆'))
    ass = build_ass(lines, dur, os.path.join(work, 'sub.ass'), W, H, font_size, margin_v)

    out = params['out']
    os.makedirs(os.path.dirname(out), exist_ok=True)
    vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
          "zoompan=z='min(1.0+0.045*on/(30*%d),1.09)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=30,"
          "subtitles='%s':fontsdir='%s'") % (W, H, W, H, max(1, int(dur) + 1), W, H, ass.replace('\\', '/').replace(':', '\\:'), FONTS_ESC)
    cmd = [FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-loop', '1', '-framerate', '30', '-i', bg,
           '-i', audio, '-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', str(params.get('crf', 20)),
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', out]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('ffmpeg rc', p.returncode, 'in %.1fs' % (time.time() - t0))
    if p.returncode != 0:
        print(p.stderr[-1500:])
        sys.exit(3)
    res = {'out': out, 'width': W, 'height': H, 'duration': round(ffprobe_duration(out), 2),
           'size_bytes': os.path.getsize(out), 'audio_duration': round(dur, 2),
           'ass': ass, 'bg': bg, 'subtitle_lines': len(lines)}
    io.open(os.path.join(work, 'render-result.json'), 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()