# 小晓健康伴侣 — AI 桌面健康助手

> 语音对话 + 定时健康提醒（喝水/站立/护眼）+ 摄像头拍照记录

## 📋 简介

**小晓健康伴侣** 是一款基于 Python (pywebview) 构建的桌面悬浮窗应用。它像一个贴心的 AI 健康管家，定时提醒你喝水、站起来活动和保护眼睛，还支持语音对话交互。

适用于：久坐的办公族、程序员、学生、自由职业者。

## ✨ 核心功能

| 功能 | 说明 |
|------|------|
| 💧 **喝水提醒** | 每 45 分钟提醒一次，多种话术切换不枯燥 |
| 🧍 **活动提醒** | 定时提醒站起来活动身体、走动 |
| 👀 **护眼提醒** | 20-20-20 法则，守护视力健康 |
| 🎙️ **语音对话** | 点击麦克风按钮，语音识别 + AI 语音回复 |
| 📸 **拍照记录** | 每次提醒自动拍照留证（可选） |
| 🖼️ **桌面悬浮窗** | 毛玻璃亚光 UI，始终置顶，可拖拽 |
| 📝 **记忆日志** | 自动记录所有提醒和交互，可追溯 |
| ⏱️ **倒计时环** | 可视化提醒间隔倒计时 |
| 🖱️ **双击互动** | 双击头像会有随机俏皮话回复 |

## 🖼️ 界面概览

```
┌──────────────────┐
│ XIAO XIAO    ● × │  ← 状态栏 + 关闭按钮
├──────────────────┤
│                  │
│   ┌──────────┐   │
│   │          │   │  ← AI 头像
│   │  📷 在线 │   │
│   └──────────┘   │
│   ┌──────────┐   │
│   │ 🎤 点击说 │   │  ← 语音交互
│   └──────────┘   │
│                  │
│  小  晓          │  ← 名称
│ AI Health Comp.  │
└──────────────────┘
```

## 🚀 快速开始

### 前置要求

- Python ≥ 3.9
- macOS（pywebview 也支持 Windows/Linux）
- 摄像头（用于拍照功能）
- 麦克风（用于语音交互）

### 安装

```bash
# 克隆仓库
git clone https://github.com/kuailiangjia-it/xiaoxiao-health-companion.git
cd xiaoxiao-health-companion

# 安装依赖
pip install -r requirements.txt
```

### 运行

```bash
python3 health_companion.py
```

或者直接从 .app 启动（macOS）：双击 `小晓健康伴侣.app`

## 🏗️ 技术架构

```
┌─────────────────────────────────────────┐
│          pywebview 窗口 (300×500)        │
│  ┌────────────────────────────────────┐ │
│  │   HTML/CSS/JS 前端                 │ │
│  │   - 毛玻璃亚光 UI                  │ │
│  │   - 倒计时环形进度条               │ │
│  │   - 麦克风 + 语音对话              │ │
│  │   - 提醒横幅                       │ │
│  └──────────┬─────────────────────────┘ │
│             │ pywebview API bridge      │
│  ┌──────────▼─────────────────────────┐ │
│  │   Python 后端 (API class)          │ │
│  │   - edge-tts 语音合成 (zh-CN)      │ │
│  │   - faster-whisper 语音识别        │ │
│  │   - ffmpeg 麦克风录音              │ │
│  │   - 健康提醒轮转引擎               │ │
│  │   - OpenCV 拍照                    │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

## 🛠️ 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 前端 | HTML/CSS/JS | 纯原生，无框架 |
| 窗口 | pywebview | 原生 macOS 窗口，frameless |
| 语音合成 | edge-tts | 微软 TTS，zh-CN-XiaoxiaoNeural |
| 语音识别 | faster-whisper | openai/whisper base 模型，CPU 推理 |
| 录音 | ffmpeg (avfoundation) | macOS 音频采集 |
| 拍照 | OpenCV (cv2) | 调用摄像头拍照 |
| 头像 | 本地图片 | 支持 JPG/PNG 头像 |

## 📁 项目结构

```
xiaoxiao-health-companion/
├── health_companion.py        # 主程序（HTML + API）
├── requirements.txt           # Python 依赖
├── launch.sh                  # .app 启动脚本
├── avatars/                   # 头像图片目录
│   ├── default.jpg
│   ├── real1.jpg / real2.jpg / real3.jpg
│   └── anime1.jpg / anime2.jpg / anime3.jpg
├── captures/                  # 提醒时拍摄的照片
├── memory/                    # 交互日志
│   ├── reminders.jsonl
│   └── conversations.jsonl
└── 小晓健康伴侣.app/           # macOS App 包
    └── Contents/
        ├── Info.plist
        ├── MacOS/launch.sh
        └── Resources/
            └── health_companion.py
```

## ⚙️ 配置

在 `health_companion.py` 中可调整以下参数：

```python
REMINDER_INTERVAL = 45 * 60  # 提醒间隔（秒），默认 45 分钟

REMINDER_TYPES = [
    {"key": "water", "messages": [...], "icon": "💧"},
    {"key": "stand", "messages": [...], "icon": "🧍"},
    {"key": "eyes",  "messages": [...], "icon": "👀"},
]
```

## 📄 许可

MIT License

---

**Made by XIAO XIAO · 守护你的健康每一天**
