# 第 5 课 · ASR 转写与字幕对齐

> 本课解决两件事：**离线把口播转成文字**，**把文字按时长对齐回画面**。
> 核心观点：**ASR 不需要 100% 准确**，80% 就够用——因为下一步是 LLM 改写，不是直接上字幕。

## 1. 为什么选 Vosk（而不是 Whisper）

| 方案 | 本机实测 | 结论 |
|---|---|---|
| **Vosk** `small-cn-0.22`（42MB，离线） | 26s 音频 **4.78~5.45s** 出结果（≈5× 实时），2 段 84 字 | ✅ 采用 |
| faster-whisper 1.2.1 + ctranslate2 4.9.3 | 加载模型即 **0xC0000005 访问违例崩溃**（int8/float32、`CT2_FORCE_CPU_ISA=AVX2` 全试过） | ❌ 本机不可用 |
| 云端 ASR（火山/阿里） | 需实名开通，有免费额度 | 备用，非必需 |

faster-whisper 精度确实更高，但在**没有 NVIDIA GPU 的 Windows CPU 机器**上，ctranslate2 的 AVX 优化容易和虚拟化/驱动冲突直接崩。课程要「学员一次跑通」，所以固定 Vosk；有 GPU 的同学换 faster-whisper 只需替换 `asr-vosk.py` 一个脚本。

安装与模型见第 1 课。

## 2. 跑一次 ASR

```powershell
python scripts\asr-vosk.py work\src-audio16k.wav work\asr.json
```

输入要求（`prepare.py` 已用 ffmpeg 转好）：

- **16kHz 单声道 PCM s16le wav**（`-ac 1 -ar 16000 -c:a pcm_s16le`）
- 采样率不是 16k 会直接断言失败（`assert w.getframerate() == 16000`），这是故意的：静默重采样比报错更难查。

输出 `asr.json`：

```json
{
  "engine": "vosk-small-cn-0.22",
  "elapsed_s": 4.78,
  "segments": [
    { "start": 3.57, "end": 20.16, "text": "发 朋友圈 要 别 半小时" },
    { "start": 20.16, "end": 25.98, "text": "这 工作流 三十秒" }
  ],
  "text": "发 朋友圈 要 别 半小时 这 工作流 三十秒"
}
```

注意 **Vosk 的中文输出是「字 + 空格」**，不是词。下游按空格切或整体当字符串都行，但**不要按字数算时长时把空格算进去**。

## 3. 80% 准确率到底够不够：真实错字样本

26s 口播的实测错字（同一条音频，B 关）：

| 原音 | Vosk 识别 |
|---|---|
| 发朋友圈要憋半小时 | 发 朋友圈 要 **别** 半小时 |
| 编一句话创意 | **便** 一句话 **倡议** |
| 生图提示词 | 生 图 提示 **此** |
| 一键分发 | **夜** 点 开 |

整体人工评估 **≈80%**。看着很糟，但看下一步：

> prompt 里明确写「转写来自本地 Vosk，可能有错字/漏字，请按上下文纠正后使用」。DeepSeek 2 秒返回，语义完整还原，「别半小时」→「憋半小时」、「倡议」→「创意」全部纠正成功。

**结论：ASR 的作用是「给 LLM 一个带噪声的草稿」，不是「给观众看的字幕」。** 谁追求 100% 转写准确率，就是在为下游 LLM 已经免费解决的问题付费。

这条在 C 关**独立复现**（第二条视频同样错字连篇、同样 2s 纠正成功），不是偶然。

## 4. 字幕从哪来：不是 ASR 时间轴，是 TTS 时长

一个反直觉的点：**字幕不要用 ASR 的时间轴**。原因：

1. 成片配音是 **edge-tts 重新念的**，语速和原片不同（实测 4.35~4.37 字/秒）；
2. ASR 时间轴对的是原片音频，套到新音频上必然错位；
3. 短句拆分也不同（改写后 5~7 行 vs ASR 的 2 段）。

所以流程是：**改写稿给出 `subtitle_lines[]`（一行一句，短句）→ 按字数比例分配 TTS 音频总时长 → 生成 ASS**。

`scripts/render.py` 的实现（已实测）：

```python
total_chars = sum(max(1, len(x)) for x in lines) or 1
t = 0.6                                  # 开头留 0.6s 铺垫
avail = max(1.0, total - t - 0.3)        # 末尾留 0.3s
for ln in lines:
    dur = avail * (max(1, len(ln)) / total_chars)   # 按字数比例
    # {\fad(120,120)} 淡入淡出 120ms，避免硬切
    body.append("Dialogue: 0,%s,%s,Main,,0,0,0,,{\\fad(120,120)}%s" % (ass_time(t), ass_time(t+dur), ln))
    t += dur
```

两个小细节：

- **`\fad(120,120)`**：字幕淡入淡出，观感提升明显，成本 0；
- **首行留 0.6s**：数字人/画面需要一点「起势」，第一句字幕立刻出现会显得抢拍。

实测 B 样片 7 行、C 样片 5 行，抽帧核对文字与配音同步（`work-b/sub.ass`、`work-c/sub.ass`）。

## 5. ASS 文件本身：样式与转义

生成的头部长这样（1080×1920 基准，`PlayResX/Y` 必须写对，否则字号会缩成蚂蚁）：

```
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, ... , Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,78,&H00FFFFFF,...,-1,0,0,0,100,100,0,0,1,3,1,2,60,60,300,1
```

- `Alignment=2` 底部居中，`MarginV=300` 让字幕落在画面下 1/6 处（竖版避开平台 UI 遮挡）；
- 字号 78 是 1080 宽下的甜点值；`buildComposeParams` 会把非法值**钳制**到 20~120 而不是报错（学员改错参数不至于链路挂掉）。

### 最容易踩的坑：libass 路径转义

`subtitles` 滤镜里 Windows 盘符的冒号必须转义，否则报 `Unable to open ...sub.ass`：

```python
ass_esc = ass.replace('\\', '/').replace(':', '\\:')     # C:/x/sub.ass -> C\:/x/sub.ass
vf = "subtitles='%s':fontsdir='%s'" % (ass_esc, FONTS_ESC)  # FONTS_ESC 同理
```

## 6. 音色与语速（可调参数）

`TTS 配音` 节点命令行：`python tts.py <script.json> <out.mp3> <voice> <rate> <clip.mp4> <frame.png>`

| 参数 | B 样片 | C 样片 | 效果 |
|---|---|---|---|
| 音色 | `zh-CN-YunxiNeural`（男） | `zh-CN-XiaoxiaoNeural`（女） | 实测 6 个 zh-CN 音色可用 |
| 语速 | `+6%` | `+8%` | 4.35~4.37 字/秒，30s 装 130 字左右 |

**字数预算公式**：`目标字数 ≈ 时长(秒) × 4.3`。写 30s 口播就给 LLM 下 120~135 字的硬约束（`buildRewritePrompt` 里就写了 95~135）。

## 7. 验收

抽 3 帧（第 1/中间/最后一句）核对：

```powershell
ffmpeg -ss 3 -i samples\out.mp4 -frames:v 1 check1.png
ffmpeg -ss 12 -i samples\out.mp4 -frames:v 1 check2.png
ffmpeg -ss 25 -i samples\out.mp4 -frames:v 1 check3.png
```

看图里字幕文字 → 听对应位置配音 → 对得上即通过。`verify.py` 只校验「字幕行数 ≥3」这类机器可判断项，**同步度必须人工看**。