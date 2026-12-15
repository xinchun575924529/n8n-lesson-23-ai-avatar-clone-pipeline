# -*- coding: utf-8 -*-
"""Vosk 本地 ASR（免费/离线）：16k 单声道 wav -> 带时间戳的分段 JSON"""
import sys, io, os, json, wave, time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import vosk

MODEL = os.environ.get('VOSK_MODEL', r'C:\tools\vosk\vosk-model-small-cn-0.22')
wav = sys.argv[1]
out = sys.argv[2]

vosk.SetLogLevel(-1)
t0 = time.time()
model = vosk.Model(MODEL)
rec = vosk.KaldiRecognizer(model, 16000)
rec.SetWords(True)

segments = []
with wave.open(wav, 'rb') as w:
    assert w.getframerate() == 16000, w.getframerate()
    while True:
        data = w.readframes(8000)
        if not data:
            break
        if rec.AcceptWaveform(data):
            r = json.loads(rec.Result())
            if r.get('text'):
                ws = r.get('result') or []
                segments.append({'start': ws[0]['start'] if ws else None,
                                 'end': ws[-1]['end'] if ws else None,
                                 'text': r['text']})
fin = json.loads(rec.FinalResult())
if fin.get('text'):
    ws = fin.get('result') or []
    segments.append({'start': ws[0]['start'] if ws else None,
                     'end': ws[-1]['end'] if ws else None,
                     'text': fin['text']})

res = {'engine': 'vosk-small-cn-0.22', 'model': MODEL, 'audio': wav,
       'elapsed_s': round(time.time() - t0, 2), 'segments': segments,
       'text': ' '.join(s['text'] for s in segments)}
io.open(out, 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps(res, ensure_ascii=False, indent=1)[:2500])