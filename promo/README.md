# promo / 样片说明

本目录存放课程样片。**当前仓库里没有 mp4 文件**——推送通道（GitHub contents API 封装）只接受文本内容，二进制视频无法入仓。

## 两条样片是什么

| 文件（本地） | 参数 | 实付 | 对标源 |
|---|---|---|---|
| `sample-B.mp4` | 1080×1920 / 30fps / **18.5s** / 1.87MB / h264+aac / 7 行字幕 | ¥0.0013 | 自有作品「社媒三件套」（43.8s 截 26s） |
| `sample-C.mp4` | 1080×1920 / 30fps / **29.9s** / 2.48MB / h264+aac / 5 行字幕 | ¥0.0017 | 自有作品「官网 AI 前台」（52.2s 截 26.1s） |

差异点（便于对比教学）：

- 音色：B = `zh-CN-YunxiNeural` +6%（男），C = `zh-CN-XiaoxiaoNeural` +8%（女）
- 画面上标：B = `AI 数字人 · 仿拍克隆`，C = `免费栈 · 零额外付费`
- 两条都有常驻 `内容由 AI 生成` 水印；人脸是**占位渲染**（PIL 头像卡 + 推镜），配音/字幕/合成全部真实

## 自己 25 秒复现一条

按 `docs/01-环境准备.md` 装好环境、`docs/04` 取到 `src-detail.json` 后：

```powershell
# 1) 下载 + 截取 + 抽 16k 音频 + 静帧
python scripts\prepare.py --detail work\src-detail.json --out-dir work --clip 26

# 2) 转写
python scripts\asr-vosk.py work\src-audio16k.wav work\asr.json

# 3) 这一段交给 n8n（DeepSeek 改写 + TTS + 合成 + 验收）
#    导入 workflows/production.json，改 3 行路径，点 Execute Workflow

# 4) 单独验收已有成片
python scripts\verify.py --out samples\out.mp4 --work work --cost work\cost.json
```

`verify.py` 会输出 6 项 checks（分辨率 / 时长 / 音轨 / 字幕行数 / 体积 / 成本）与 `cost_total_cny`。

## 获取视频文件

- 课程群文件 / 课程站样片段落；
- 或者按上面步骤自己跑一条——**这才是本课程的目的**，样片只是给你一个「跑对了长什么样」的参照。

## 合规

样片仅用于课程演示（`docs/合规声明.md`）：禁止当作成品模板二次分发，禁止去掉「内容由 AI 生成」标识后再发布。

---

> 附注：`_probe.txt` 是推送通道探测残留，无实际内容，可忽略/删除。