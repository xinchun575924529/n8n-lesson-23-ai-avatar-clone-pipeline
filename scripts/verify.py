# -*- coding: utf-8 -*-
"""成片验收 + 单条成本核算
用法: python verify.py --out xx.mp4 --work work --cost dict.json
"""
import sys, io, os, json, subprocess, argparse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
FFMPEG = os.environ.get('FFMPEG', r'C:\tools\ffmpeg\bin\ffmpeg.exe')


def probe(path):
    p = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    info = {'duration': 0.0, 'width': 0, 'height': 0, 'has_audio': False, 'vcodec': '', 'acodec': ''}
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            hms = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = hms.split(':')
            info['duration'] = round(int(h) * 3600 + int(m) * 60 + float(s), 2)
        if 'Video:' in line and 'Stream' in line:
            info['vcodec'] = line.split('Video:')[1].strip().split(',')[0].split(' ')[0]
            import re
            m = re.search(r'(\d{3,4})x(\d{3,4})', line)
            if m:
                info['width'], info['height'] = int(m.group(1)), int(m.group(2))
        if 'Audio:' in line and 'Stream' in line:
            info['has_audio'] = True
            info['acodec'] = line.split('Audio:')[1].strip().split(',')[0].split(' ')[0]
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--cost', required=True, help='cost items json')
    a = ap.parse_args()
    info = probe(a.out)
    size = os.path.getsize(a.out)
    ass = os.path.join(a.work, 'sub.ass')
    ass_lines = 0
    if os.path.exists(ass):
        ass_lines = len([l for l in io.open(ass, encoding='utf-8-sig').read().splitlines() if l.startswith('Dialogue:')])
    cost = json.loads(io.open(a.cost, encoding='utf-8-sig').read())
    total = round(sum(float(x['cny']) for x in cost['items']), 4)

    checks = [
        {'name': '分辨率 1080x1920', 'ok': info['width'] == 1080 and info['height'] == 1920,
         'got': '%dx%d' % (info['width'], info['height'])},
        {'name': '时长 ≤30s 且 ≥10s', 'ok': 10 <= info['duration'] <= 30, 'got': info['duration']},
        {'name': '含音轨', 'ok': info['has_audio'], 'got': info['acodec']},
        {'name': '字幕行 ≥3', 'ok': ass_lines >= 3, 'got': ass_lines},
        {'name': '文件 ≥300KB', 'ok': size >= 300000, 'got': size},
        {'name': '成本 ≤8 元/条', 'ok': total <= 8.0, 'got': total},
    ]
    ok = all(c['ok'] for c in checks)
    res = {'ok': ok, 'out': a.out, 'info': info, 'size_bytes': size, 'ass_lines': ass_lines,
           'cost_items': cost['items'], 'cost_total_cny': total, 'checks': checks}
    io.open(os.path.join(a.work, 'verify-result.json'), 'w', encoding='utf-8').write(
        json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if not ok:
        sys.exit(5)


if __name__ == '__main__':
    main()