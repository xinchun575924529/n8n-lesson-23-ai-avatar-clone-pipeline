# -*- coding: utf-8 -*-
"""第 1 步：解析结果落盘后 -> 无水印直链下载 -> 截取前 N 秒 -> 抽 16k 音频 + 静帧
用法: python prepare.py --detail src-detail.json --out-dir work --clip 26
"""
import sys, io, os, json, time, argparse, subprocess
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
FFMPEG = os.environ.get('FFMPEG', r'C:\tools\ffmpeg\bin\ffmpeg.exe')
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0")


def duration(path):
    p = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            hms = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = hms.split(':')
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--detail', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--clip', type=float, default=26)
    a = ap.parse_args()
    det = json.loads(io.open(a.detail, encoding='utf-8-sig').read())
    if isinstance(det, str):
        det = json.loads(det)
    os.makedirs(a.out_dir, exist_ok=True)
    vid = det['id']
    src = os.path.join(a.out_dir, 'src-%s.mp4' % vid)

    if not (os.path.exists(src) and os.path.getsize(src) > 200000):
        urls = sorted(det['play'], key=lambda u: 0 if '/aweme/v1/play/' in u else 1)
        ok = False
        for u in urls:
            t0 = time.time()
            try:
                with requests.get(u, headers={'User-Agent': UA, 'Referer': 'https://www.douyin.com/',
                                              'Range': 'bytes=0-'}, stream=True, timeout=40) as r:
                    if r.status_code not in (200, 206):
                        continue
                    n = 0
                    with io.open(src, 'wb') as f:
                        for chunk in r.iter_content(262144):
                            f.write(chunk); n += len(chunk)
                if n > 200000:
                    ok = True
                    print('download ok %d bytes in %.1fs' % (n, time.time() - t0))
                    break
            except Exception as e:
                print('download err', type(e).__name__, str(e)[:100])
        if not ok:
            print(json.dumps({'ok': False, 'stage': 'download'}, ensure_ascii=False))
            sys.exit(4)

    clip = os.path.join(a.out_dir, 'clip.mp4')
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-t', str(a.clip), '-i', src,
                    '-c', 'copy', clip], check=True)
    wav = os.path.join(a.out_dir, 'src-audio16k.wav')
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-t', str(a.clip), '-i', src,
                    '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', wav], check=True)
    frame = os.path.join(a.out_dir, 'frame.png')
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', '4', '-i', clip,
                    '-frames:v', '1', frame], check=True)
    res = {'ok': True, 'video_id': vid, 'src': src, 'src_bytes': os.path.getsize(src),
           'src_duration': round(duration(src), 2), 'clip': clip, 'clip_duration': round(duration(clip), 2),
           'wav': wav, 'wav_duration': round(duration(wav), 2), 'frame': frame}
    io.open(os.path.join(a.out_dir, 'prepare-result.json'), 'w', encoding='utf-8').write(
        json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main()