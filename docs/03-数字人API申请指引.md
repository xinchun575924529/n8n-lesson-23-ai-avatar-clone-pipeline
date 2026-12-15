# 第 3 课 · 数字人 API 申请指引（含占位版替换法）

> 本课是整门课**唯一的付费环节**，也是最多人卡住的地方。
> 研发时的实测结论：**三家主流视频生成 API 都能申请，本机实测三家全部「服务在线、只差一把 Key」**。

## 1. 实测现状（2026-12-14，零成本探针）

| # | 平台 / 端点 | 探针结果 | 结论 |
|---|---|---|---|
| 1 | 火山方舟 `POST https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks` | **HTTP 401** | 服务在线，缺 Key；需实名 + 开通「视频生成」模型 + 建 API Key |
| 2 | 可灵开放平台 `POST https://api-beijing.klingai.com/v1/videos/text2video` | **HTTP 405** | 服务在线（方法不符）；需实名，AK/SK 换 JWT 后调用 |
| 3 | 阿里百炼 DashScope `video-synthesis` | **HTTP 401** | 服务在线；需在百炼控制台开通模型 |
| 4 | 即梦 `jimeng.jianying.com` | 网页产品，无公开 API | 与火山 seedance 同引擎 → **只能走火山方舟** |

> 探针只打到「鉴权失败」这一层，**没有产生任何费用**，也没注册任何新账号。
> 结论：401/405 不是「不能用」，而是「还没开户」。这类错误体和 `404 Not Found` 要分清——前者值得去申请，后者说明端点过时。

## 2. 三家申请路径（按推荐度排序）

### 2.1 火山方舟 · seedance（首选：本课程 JSON 已内置该节点）

1. 注册火山引擎 https://www.volcengine.com/ → **实名认证**（个人：身份证 + 人脸；企业：营业执照）。
2. 进入「火山方舟」控制台 https://console.volcengine.com/ark → 「开通服务」。
3. 「模型广场」搜索 `seedance`（如 `doubao-seedance-1-0-pro-250528`）→ 开通/申请体验额度。
4. 「API Key 管理」→ 新建 → 复制。
5. n8n 里新建 Header Auth 凭据：Header Name `Authorization`，Value `Bearer YOUR_ARK_API_KEY`。

**为什么首选**：`workflows/production.json` 的 `数字人出片(火山 seedance)` 节点就是照它的任务接口写的，body 只需改 `duration`；出片是竖版 9:16，直接接进合成链路。

### 2.2 可灵开放平台（备选：出片质量口碑好）

1. https://klingai.com/ 注册 → 「开放平台」https://app.klingai.com/cn/dev 申请开发者。
2. 实名 + 创建应用 → 拿 `AccessKey` / `SecretKey`。
3. 调用前用 AK/SK 生成 **JWT**（HS256，payload 含 `iss=ak`、`exp`、`nbf`），放进 `Authorization: Bearer <jwt>`。
4. 任务制：`POST /v1/videos/text2video` 提交 → 拿 `task_id` → 轮询 `GET /v1/videos/text2video/{task_id}` 直到 `task_status=succeed`。

**差异**：可灵要自己做 JWT 签名，比火山多一步；n8n 里可用一个 Code 节点算 JWT（Node 内置 `crypto`）。

### 2.3 阿里百炼 · 万相（备选：已有阿里云账号的人最省事）

1. https://bailian.console.aliyun.com/ → 开通百炼 → 实名（阿里云账号已有则一步过）。
2. 「模型广场」开通 `wan2.x` 视频生成类模型 → 创建 API-KEY（阿里云那串固定前缀的密钥，创建后只显示一次，注意别泄露）。
3. 调用：`POST https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis`，异步任务需带 `X-DashScope-Async: enable`，再轮询 task。

## 3. 占位版：现在的状态是什么

因为「实名认证无法在无人值守下完成」，本课程的数字人槽位用**本地占位渲染**跑通全链路：

- `scripts/render.py` 用 PIL 画一张 1080×1920 背景：模糊压暗的对标视频静帧 + 头像圆环 + 人形剪影 + 「AI」角标 + 主播名。
- 配音是 edge-tts 真声音，字幕是真对齐，**只有「人脸」是占位**。
- 画面上有常驻标注：`（数字人占位 · 接火山/可灵 API 即替换）`，避免把样片误当真实数字人交付。
- 右下角常驻 `内容由 AI 生成` 水印（合规动作，接真 API 后也保留）。

样片见 `promo/sample-B.mp4`、`promo/sample-C.mp4`。

## 4. 从占位版换成真 API（4 步）

### 步骤 1 · 启用节点

打开 `workflows/production.json`，`数字人出片(火山 seedance)` 节点当前是 **disabled**（灰色）。右键 → Enable。

### 步骤 2 · 填凭据

节点 Authentication = Generic Credential Type → Header Auth → 选第 2 课建的 `火山方舟 Ark`。

### 步骤 3 · 改 body 参数

现成 body（已内置）：

```json
{
  "model": "doubao-seedance-1-0-pro-250528",
  "content": [{ "type": "text", "text": "{{ $('解析改写稿').first().json.voiceover.join('。') }}" }],
  "ratio": "9:16",
  "duration": 5,
  "watermark": false
}
```

- `duration` 受模型档位限制（常见 5s / 10s），**长口播要分段生成再拼接**；
- 想让人物「说话」而不是「生成画面」，把 `content` 里的 text 换成「图片 + 音频」双输入（seedance 支持 image/audio 参考），或换平台的数字人专用接口。

### 步骤 4 · 加轮询 + 接回合成

火山是**异步任务制**：POST 返回 `{"id": "cgt-xxx"}` → 再 `GET /api/v3/contents/generations/tasks/{id}` 轮询到 `status=succeeded` → 取 `content.video_url` 下载成本地 mp4。

接回主链路有两种做法：

| 做法 | 改哪里 | 适合 |
|---|---|---|
| A. 数字人视频当**背景层** | `合成参数与成本` 里的 `frame` 从静帧 png 换成数字人 mp4，`render.py` 的 `-loop 1` 去掉 | 想保留对标画面做画中画 |
| B. 数字人视频当**主画面**，只叠字幕 | 直接 `ffmpeg -i human.mp4 -vf subtitles=sub.ass` | 纯口播号（推荐） |

成本记账：`estimateCost` 里 `seedance` 分支按 `¥0.10/秒` 算，30s ≈ ¥3.00；可灵 `¥0.12/秒`，30s ≈ ¥3.60。改单价只需改这一个函数。

## 5. 常见坑

| 现象 | 原因 | 处置 |
|---|---|---|
| 401 `AuthenticationError` | Key 错 / 没加 `Bearer ` 前缀 / 模型没开通 | 先 curl 打 `/api/v3/models` 验证 Key |
| 404 | 模型 ID 写错或已下线 | 用控制台「模型广场」里的**完整 ID**（带日期后缀） |
| 400 `ratio invalid` | 竖版参数写法不同 | 火山用 `9:16`，DashScope 用 `size: "720*1280"` |
| 任务一直 `running` | 排队 / 审核 | 轮询间隔 ≥5s，超时 180s 就重试一次 |
| 出片带平台水印 | 免费额度版强制水印 | 只能付费档去水印；课程不教绕水印 |
| 生成 5s 但口播 28s | 单次时长上限 | 分段生成（5s×6）再 `ffmpeg concat` 拼接 |

## 6. 合规红线（第 7 课详述）

- 用**自己的**肖像或已获授权的人物形象；
- 不生成他人面孔做「换脸复刻」；
- 发布时必须声明「内容由 AI 生成」；
- 平台对 AI 内容的标识要求（抖音的 AI 内容标签）必须勾选，不做规避。