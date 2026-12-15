# -*- coding: utf-8 -*-
"""edge-tts 免费配音：script.json 的 voiceover -> mp3；同时抽源视频静帧做背景
用法: python tts.py <script.json> <out.mp3> [voice] [rate] [frame.mp4] [frame.png]
"""
import sys, io, os, json, subprocess, asyncio

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import edge_tts

FFMPEG = os.environ.get('FFMPEG', r'C:\tools\ffmpeg\bin\ffmpeg.exe')


def dur(path):
    p = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, text=True, encoding='utf-8', errors='replace')
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            hms = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = hms.split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


async def synth(text, out, voice, rate):
    comm = edge_tts.Communicate(text, voice, rate=rate)
    await comm.save(out)


def main():
    script_p, out = sys.argv[1], sys.argv[2]
    voice = sys.argv[3] if len(sys.argv) > 3 else 'zh-CN-YunxiNeural'
    rate = sys.argv[4] if len(sys.argv) > 4 else '+6%'
    src_mp4 = sys.argv[5] if len(sys.argv) > 5 else None
    frame_png = sys.argv[6] if len(sys.argv) > 6 else None
    script = json.load(io.open(script_p, encoding='utf-8'))
    lines = script.get('voiceover') or []
    text = '。'.join(x.strip('。') for x in lines) + '。'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    asyncio.run(synth(text, out, voice, rate))
    d = dur(out)
    res = {'audio': out, 'voice': voice, 'rate': rate, 'chars': len(text), 'duration': round(d, 2),
           'chars_per_sec': round(len(text) / d, 2) if d else 0, 'text': text}
    if src_mp4 and frame_png:
        subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', '4', '-i', src_mp4,
                        '-frames:v', '1', frame_png], check=True)
        res['frame'] = frame_png
    io.open(os.path.join(os.path.dirname(out), 'tts-result.json'), 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'text'}, ensure_ascii=False))


if __name__ == '__main__':
    main()