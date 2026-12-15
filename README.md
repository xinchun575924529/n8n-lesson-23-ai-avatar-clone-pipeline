# AI 数字人仿拍爆款 · n8n 国内版流水线

> 把一条爆款视频**拆开重拍**：取源 → 转写 → 拆结构 → 换主体 → 数字人出片 → 字幕合成 → 人工确认发布。
> 全程国产工具栈、免费额度可跑、工作流 JSON 可直接导入。

- 课程编号：**23**（基于 n8n 模板 [4110](https://n8n.io/workflows/4110/) 的国内版重构，非翻译、非复刻）
- 技术栈：n8n 2.33.3 · Vosk 0.22（本地 ASR）· edge-tts · FFmpeg + libass · DeepSeek · 火山/可灵/DashScope（可选）
- 单条成本：**免费栈 ¥0.0013~0.0017**；接真数字人 **30s ≈ ¥3**（区间 ¥3~8）

## 样片（真跑出来的，不是示意）

| 样片 | 参数 | 实付 |
|---|---|---|
| `promo/sample-B.mp4` | 1080×1920 / 18.5s / 1.87MB / 7 行字幕 / 男声 Yunxi +6% | ¥0.0013 |
| `promo/sample-C.mp4` | 1080×1920 / 29.9s / 2.48MB / 5 行字幕 / 女声 Xiaoxiao +8% | ¥0.0017 |

> ⚠️ 样片文件（mp4）**未入库**：当前推送通道只收文本，二进制视频没法入仓。参数、对比与获取方式见 **[promo/README.md](promo/README.md)**；自己跑一条只需 25 秒（见同一文档）。

两条都带常驻 `内容由 AI 生成` 水印与 `数字人占位 · 接火山/可灵 API 即替换` 标注。
**画面里的人脸是占位渲染**（PIL 头像卡 + 推镜），配音、字幕、合成、验收全部真实。

## 实测数据（都来自研发时的执行记录）

| 指标 | 数值 |
|---|---|
| 生产版节点数 | 17（含 2 个便签 + 1 个禁用槽位），主链路 14 |
| L2-A 单测 | 40/40 断言全绿，执行 1.7s |
| L2-B 端到端 | 全绿，23.6s，样片 1.87MB |
| L2-C 免费栈复跑 | 全绿，26.2s，样片 2.48MB，`zero_extra_cost=true` |
| ASR 速度 | 26s 音频 4.78~5.45s（≈5× 实时），准确率 ≈80%（LLM 可纠正） |
| 成片自动验收 | 6/6（分辨率 / 时长 / 音轨 / 字幕行数 / 体积 / 成本） |

## 环境要求

| 组件 | 版本（本机实测） |
|---|---|
| Windows | 10.0.22631（Win10 1809+ 亦可） |
| Node.js | v22.19.0 / v24.13.0 |
| n8n | 2.33.3（**自托管**，Cloud 无 Execute Command） |
| Python | 3.11.9（`pip install vosk edge-tts Pillow requests`） |
| FFmpeg | 9.0.2 essentials（注意：**无 ffprobe**） |
| Vosk 模型 | `vosk-model-small-cn-0.22`（42MB，离线） |

## 三步跑起来

```powershell
# 1) 装环境（详见 docs/01-环境准备.md）
npm install -g n8n@2.33.3
python -m pip install vosk edge-tts Pillow requests
n8n start

# 2) 导入 workflows/production.json，改「配置」节点里的 3 行路径
#    BASE / WORK / SAMPLES -> 你自己的目录（正斜杠）
#    并把 src-detail.json 放到 BASE 下（取法见 docs/04）

# 3) 建 Header Auth 凭据 "DeepSeek API"（Bearer YOUR_DEEPSEEK_KEY），点 Execute Workflow
```

想先零花费验证链路是否通：导入 `workflows/L2A-unit.json` 跑单测，40 条断言、1.7 秒、不调任何外部接口。

## 目录导航

```
README.md                      ← 你在这里
workflows/
  production.json              生产版（17 节点，数字人槽位默认 disabled）
  L2A-unit.json                单测版（2 节点，40 条断言，¥0）
  L2B-integration.json         B 关集成版（14 节点，真跑一条）
  L2C-free-stack.json          C 关免费栈版（14 节点，零额外付费复跑）
docs/
  01-环境准备.md               Windows 全家桶安装 + 三分钟自检
  02-凭据与免费额度.md         Key 放哪、各服务免费额度、脱敏自检
  03-数字人API申请指引.md      火山/可灵/百炼申请路径 + 占位版换真 API
  04-抖音下载与文件契约.md     yt-dlp 403 与 stdout 恒空的两大坑
  05-ASR与字幕对齐.md          Vosk 80% 够用 + ASS 时间轴分配
  06-成本核算.md               ¥0.0017 / ¥3 / ¥3~8 三个数怎么来的
  合规声明.md                  必读：用途、二创、肖像权、平台条款
exercises/
  01-改音色与语速.md           ★☆☆ 20min ¥0
  02-换对标源.md               ★★☆ 40min ¥0.002
  03-接真数字人API.md          ★★★ 2h ¥1~5
  04-加发布节点.md             ★★☆ 1h ¥0
scripts/
  prepare.py                   直链下载 + 截取 + 抽 16k 音频 + 静帧
  asr-vosk.py                  Vosk 离线转写（带时间戳分段）
  tts.py                       edge-tts 配音 + 抽帧
  render.py                    PIL 背景 + ASS 字幕 + FFmpeg 合成
  verify.py                    6 项成片验收 + 成本合计
promo/
  README.md                    样片参数/对比/复现命令（mp4 未入库）
site/
  index.html                   单页课程站（大纲/样片/远程部署/合规）
```

## 工作流长什么样

```
Manual Trigger
  └ 配置（路径 + 选题 + 音色 + 输出名，读 src-detail.json）
     └ 下载与切片        → prepare-result.json
        └ ASR 转写       → asr.json
           └ ASR 契约校验（校验 exitCode + 字段 + 时间轴）
              └ 构建改写 Prompt（结构保留/主体替换/95~135 字/AI 声明）
                 └ DeepSeek 改写（deepseek-chat，凭据注入）
                    └ 解析改写稿 → script.json
                       └ TTS 配音 → tts-result.json
                          └ 合成参数与成本 → render-params.json + cost.json
                             └ FFmpeg 合成 → render-result.json
                                └ 成片校验与成本 → verify-result.json
                                   └ 发布参数(dry-run) → publish-params.json
                                      └ 完成

旁路（默认 disabled）：数字人出片(火山 seedance)  ← 拿到 Key 后启用，见 docs/03
```

## 三个设计决定（也是踩坑结论）

1. **数字人是「可替换槽位」而不是链路依赖**。三家国内视频生成 API 本机实测全部 401/405（服务在线、只差实名开通），所以课程用占位渲染跑通其余 100%，学员拿到 Key 只改一个节点。
2. **节点之间传数据走「文件契约」**。Windows 下 n8n 的 Execute Command **stdout 恒为空**（exitCode=0 也空），所以每个脚本写 `*-result.json`，下游 `fs.readFileSync` 读，并把 `exitCode` 当失败信号。
3. **发布默认 dry-run + manual trigger**。`buildPublishParams` 强制 `dry_run=true / manual_trigger=true`，正文缺 AI 声明自动补 `内容由AI生成`。不做自动定时发布。

## 脱敏自检（提交前必跑）

```powershell
Get-ChildItem -Recurse -File -Include *.md,*.json,*.py,*.js,*.html |
  Select-String -Pattern '[s]k-[A-Za-z0-9]{10,}','[d]eepseek-key','[a]pp_secret','[A]KID','Bearer [A-Za-z0-9]{20,}'
```

期望：**0 命中**。本仓库所有密钥位均为 `YOUR_DEEPSEEK_KEY` / `YOUR_ARK_API_KEY` 之类占位符。
（若命中 `vosk-small-cn-0.22`，那是 Vosk 模型名里带 `s`+`k`+短横线造成的正则误报，看上下文即可。）

## 合规

**仅学习用途。** 不提供作品搬运方案，不教去水印、不教绕过平台风控；拆解对象须为自有或已授权作品；发布须标注「内容由 AI 生成」并遵守平台条款与肖像权规定。
完整条款见 [docs/合规声明.md](docs/合规声明.md)（买课前请读完）。

## 许可

代码与文档：MIT（转载/二次分发请保留本 README 与合规声明）。
样片：仅用于课程演示，禁止当作成品模板二次分发。

## 需要人帮你配

单页课程站：[site/index.html](site/index.html)（含 ¥99 远程部署服务入口）。