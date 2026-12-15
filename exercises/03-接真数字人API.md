# 练习 3 · 接真数字人 API（把占位换成真出片）

**难度** ★★★ ｜ **预计 2 小时** ｜ **花费 ¥1~5（视平台体验额度）**

## 目标

启用 `数字人出片(火山 seedance)` 节点，加一个轮询节点，把真出片接回合成链路，产出一条**有真实数字人画面**的成片。

> 这是整门课唯一花钱的练习。没申请到 Key 也能做前半段（拿到任务 ID 即算通过 1~3 项）。

## 前置

- 第 3 课已读完，已拿到 `火山方舟 Ark` 凭据（Header Auth，`Bearer YOUR_ARK_API_KEY`）。
- 已有能出片的基线工作流（练习 1 或 2 的产物）。

## 步骤

### A. 先裸跑一次（不进 n8n）

```powershell
# 提交任务
curl.exe -X POST https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks ^
  -H "Authorization: Bearer YOUR_ARK_API_KEY" -H "Content-Type: application/json" ^
  -d "{\"model\":\"doubao-seedance-1-0-pro-250528\",\"content\":[{\"type\":\"text\",\"text\":\"一位主播在镜头前介绍 AI 工作流\"}],\"ratio\":\"9:16\",\"duration\":5}"
```

拿到 `{"id":"cgt-..."}` 就说明 401 已解决。

### B. 在 n8n 里接线

1. 启用节点，选凭据。
2. 节点后新增 HTTP Request（GET）：
   `https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{{ $json.id }}`
   同凭据；加一个 `Wait` 节点（5s）循环，直到 `status === 'succeeded'`（最多 6 轮）。
3. 取 `content.video_url`，用 HTTP Request（Response Format = File）下载成 `work/human.mp4`。
4. 改 `合成参数与成本`：把 `frame` 从静帧 png 换成 `human.mp4`，并在 `render.py` 的 ffmpeg 命令里**去掉 `-loop 1`**：
   ```
   ffmpeg -i human.mp4 -i tts.mp3 -vf "subtitles=sub.ass" -c:v libx264 -crf 20 ...
   ```
5. 跑一次，看 `verify-result.json` 与 `cost.json`。

## 验收标准

| # | 检查项 | 通过条件 |
|---|---|---|
| 1 | 鉴权 | 提交任务返回 200 且含 `id` |
| 2 | 轮询 | 最多 6 轮内 `status=succeeded`（记录实际轮数） |
| 3 | 素材 | `work/human.mp4` 存在，≥ 500KB，可播放 |
| 4 | 合成 | 成片 1080×1920，画面是**数字人视频**（不是静态头像卡） |
| 5 | 成本 | `cost.json` 里数字人项 > 0，`verify.py` 第 6 项仍通过（≤¥8） |
| 6 | 合规 | 「内容由 AI 生成」水印与 AI 标签仍在 |
| 7 | 复盘 | 写 100 字：第一次裸跑报什么错、怎么解决的 |

## 常见卡点

| 现象 | 处置 |
|---|---|
| 400 `model not found` | 模型 ID 要带日期后缀，抄控制台完整 ID |
| 400 `duration invalid` | 该模型只支持 5s/10s，长口播要分段生成再 `concat` |
| 一直 `running` | 轮询间隔 ≥5s；超过 3 分钟换一条 prompt 重试 |
| 出片横版 | `ratio` 写 `9:16`；DashScope 则是 `size: "720*1280"` |
| n8n 下载 url 变 0 字节 | 视频 URL 有时效，先落盘再合成，别在表达式里来回传 |

## 分段生成（长口播）

```powershell
# 5s x 6 段 -> 拼接
ffmpeg -f concat -safe 0 -i list.txt -c copy human-full.mp4
```

`list.txt` 里每行 `file 'seg-01.mp4'`。

## 思考题

为什么把数字人视频当**主画面**比当**背景层**更省事？（答：当背景层要处理画中画缩放/留白/字幕避让，且声音要对齐两层；主画面只需叠字幕）

## 交作业

`human.mp4` 首帧截图 + `cost.json` + 100 字复盘，标注「练习3」。