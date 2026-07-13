"""
小晓健康伴侣 — 桌面悬浮窗
功能：语音对话 + 自动健康提醒（喝水/站立/护眼）+ 摄像头拍照记录
"""

import webview
import threading
import subprocess
import asyncio
import tempfile
import os
import json
import time
import base64
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
AVATAR_DIR = BASE_DIR / "avatars"
MEMORY_DIR = BASE_DIR / "memory"
REMINDERS_FILE = MEMORY_DIR / "reminders.jsonl"
CAPTURES_DIR = BASE_DIR / "captures"

# 确保目录存在
MEMORY_DIR.mkdir(exist_ok=True)
CAPTURES_DIR.mkdir(exist_ok=True)

# ─── 健康提醒配置 ───
REMINDER_INTERVAL = 45 * 60  # 45分钟提醒一次
REMINDER_TYPES = [
    {
        "key": "water",
        "messages": [
            "该喝水啦！补充水分很重要哦～",
            "喝口水吧，身体会感谢你的！",
            "久坐不喝水可不行，来一杯温水吧～",
            "记得喝水哦，保持水润状态！",
        ],
        "icon": "💧"
    },
    {
        "key": "stand",
        "messages": [
            "坐了好久啦，站起来活动活动吧！",
            "该起来走走了，伸展一下身体～",
            "久坐伤身！站起来转转吧～",
            "动一动！做几个拉伸动作也很好呀～",
        ],
        "icon": "🧍"
    },
    {
        "key": "eyes",
        "messages": [
            "眼睛累了吧？看看远处休息一下～",
            "保护视力！看看窗外绿色植物吧～",
            "20-20-20法则：每20分钟看20英尺远处20秒！",
            "眨眨眼，转转眼球，放松一下～",
        ],
        "icon": "👀"
    },
]

# 状态记录
_last_reminder_time = time.time()
_reminder_round = 0  # 轮次计数，0=water, 1=stand, 2=eyes


def get_avatar_b64():
    for name in ["real3.jpg", "real2.jpg", "real1.jpg", "default.jpg"]:
        p = AVATAR_DIR / name
        if p.exists() and p.stat().st_size > 5000:
            with open(str(p), "rb") as f:
                data = base64.b64encode(f.read()).decode()
            return f"data:image/jpeg;base64,{data}"
    return ""


def capture_photo():
    """拍照"""
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return None
        ret, frame = cap.read()
        cap.release()
        if ret:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = CAPTURES_DIR / f"capture_{ts}.jpg"
            cv2.imwrite(str(path), frame)
            return str(path)
    except Exception as e:
        print(f"拍照失败: {e}")
    return None


def log_reminder(reminder_type, message, photo_path=None):
    """记录提醒到 jsonl"""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "type": reminder_type,
        "message": message,
        "photo": photo_path,
    }
    with open(str(REMINDERS_FILE), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def build_html(avatar_b64):
    html = """<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
*{margin:0;padding:0;box-sizing:border-box;user-select:none}
body{background:#0a0a1a;font-family:'PingFang SC','Noto Sans SC',sans-serif;overflow:hidden;color:#fff}
.ct{width:100vw;height:100vh;position:relative;display:flex;flex-direction:column;align-items:center;overflow:hidden}

.bg{position:absolute;inset:0;background:linear-gradient(160deg,#0c0c2e,#1a1a4e 50%,#131340)}
.glow{position:absolute;border-radius:50%;filter:blur(60px);pointer-events:none}
.g1{width:180px;height:180px;background:rgba(99,102,241,0.1);top:5%;left:5%;animation:dr 8s ease-in-out infinite}
.g2{width:140px;height:140px;background:rgba(236,72,153,0.08);bottom:12%;right:3%;animation:dr 8s ease-in-out infinite 3s}
@keyframes dr{0%,100%{transform:translate(0,0)}50%{transform:translate(12px,-8px)}}

.top{width:100%;height:32px;display:flex;align-items:center;justify-content:space-between;padding:0 12px;background:rgba(0,0,0,0.3);border-bottom:1px solid rgba(99,102,241,0.12);z-index:100;-webkit-app-region:drag;flex-shrink:0}
.top-l{color:rgba(167,139,250,0.7);font-size:10px;letter-spacing:3px}
.top-r{display:flex;align-items:center;gap:8px}
.dot{width:6px;height:6px;background:#22c55e;border-radius:50%;box-shadow:0 0 5px rgba(34,197,94,0.5);animation:sp 2s ease-in-out infinite}
@keyframes sp{0%,100%{opacity:1}50%{opacity:0.4}}
.x{-webkit-app-region:no-drag;width:16px;height:16px;border-radius:50%;background:rgba(239,68,68,0.5);border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;font-size:10px;color:#fff}
.x:hover{background:#ef4444}

.bbl{position:absolute;top:38px;left:50%;transform:translateX(-50%);background:rgba(30,27,75,0.92);backdrop-filter:blur(10px);border:1px solid rgba(99,102,241,0.35);border-radius:12px;padding:8px 14px;font-size:12px;max-width:260px;text-align:center;line-height:1.5;opacity:0;transition:opacity 0.4s;z-index:50;pointer-events:none}
.bbl.show{opacity:1}

.reminder-banner{
  position:absolute;top:0;left:0;right:0;
  background:linear-gradient(135deg,rgba(34,197,94,0.9),rgba(16,185,129,0.9));
  padding:8px 12px;display:flex;align-items:center;justify-content:center;gap:8px;
  font-size:12px;font-weight:600;z-index:200;
  transform:translateY(-100%);transition:transform 0.4s cubic-bezier(0.4,0,0.2,1);
  box-shadow:0 4px 20px rgba(34,197,94,0.3);
}
.reminder-banner.show{transform:translateY(0)}
.reminder-banner .icon{font-size:18px}
.reminder-banner .text{flex:1}
.reminder-banner .dismiss{
  -webkit-app-region:no-drag;background:rgba(255,255,255,0.2);border:none;
  color:white;padding:2px 10px;border-radius:10px;font-size:10px;cursor:pointer;
}
.reminder-banner .dismiss:hover{background:rgba(255,255,255,0.3)}

.mid{flex:1;display:flex;align-items:center;justify-content:center;padding:8px 12px;position:relative}
.frame{
  width:220px;height:310px;border-radius:20px;overflow:hidden;position:relative;
  box-shadow:0 0 30px rgba(99,102,241,0.15),0 0 60px rgba(139,92,246,0.08),inset 0 0 20px rgba(0,0,0,0.2);
  border:1px solid rgba(99,102,241,0.2);
  animation:br 3s ease-in-out infinite;
}
@keyframes br{0%,100%{transform:scale(1)}50%{transform:scale(1.006)}}
.frame img{width:100%;height:100%;object-fit:cover;object-position:top center;transition:transform 0.3s}
.frame:hover img{transform:scale(1.03)}
.frame::after{content:'';position:absolute;bottom:0;left:0;right:0;height:80px;background:linear-gradient(transparent,rgba(19,19,64,0.95));pointer-events:none}
.shine{position:absolute;top:0;left:0;right:0;height:40%;background:radial-gradient(ellipse at 30% 20%,rgba(255,255,255,0.06) 0%,transparent 60%);pointer-events:none}
.badge{position:absolute;top:10px;right:10px;background:rgba(34,197,94,0.85);font-size:8px;padding:2px 7px;border-radius:8px;display:flex;align-items:center;gap:3px}
.badge::before{content:'';width:4px;height:4px;background:white;border-radius:50%;animation:sp 1.5s ease-in-out infinite}

.speaking .frame{animation:sk 0.4s ease-in-out infinite}
@keyframes sk{0%,100%{transform:scale(1) rotate(0)}50%{transform:scale(1.005) rotate(0.3deg)}}

.timer-ring{
  position:absolute;top:38px;right:8px;
  width:36px;height:36px;z-index:60;
  -webkit-app-region:no-drag;cursor:pointer;
}
.timer-ring svg{width:100%;height:100%;transform:rotate(-90deg)}
.timer-ring .bg-circle{fill:none;stroke:rgba(255,255,255,0.08);stroke-width:3}
.timer-ring .fg-circle{fill:none;stroke:rgba(34,197,94,0.6);stroke-width:3;stroke-linecap:round;transition:stroke-dashoffset 1s linear}
.timer-ring .label{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:8px;color:rgba(167,139,250,0.6)}
.timer-ring:hover .fg-circle{stroke:rgba(34,197,94,0.9)}

.mic-area{
  position:absolute;bottom:68px;left:50%;transform:translateX(-50%);
  display:flex;flex-direction:column;align-items:center;gap:6px;z-index:60;
  -webkit-app-region:no-drag;
}
.mic-btn{
  width:52px;height:52px;border-radius:50%;border:2px solid rgba(139,92,246,0.5);
  background:rgba(99,102,241,0.2);cursor:pointer;display:flex;align-items:center;justify-content:center;
  transition:all 0.3s;position:relative;z-index:2;
}
.mic-btn:hover{background:rgba(99,102,241,0.35);border-color:rgba(139,92,246,0.8)}
.mic-btn svg{width:22px;height:22px;fill:white;opacity:0.8}
.mic-btn.recording{background:rgba(239,68,68,0.3);border-color:rgba(239,68,68,0.7)}
.mic-btn.recording svg{opacity:1;animation:micPulse 0.8s ease-in-out infinite}
@keyframes micPulse{0%,100%{opacity:1}50%{opacity:0.5}}

.ripple{
  position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);
  border-radius:50%;border:2px solid rgba(99,102,241,0.4);
  opacity:0;pointer-events:none;
}
.recording .ripple{animation:rippleOut 1.5s ease-out infinite;}
.ripple:nth-child(2){animation-delay:0s !important}
.ripple:nth-child(3){animation-delay:0.5s !important}
.ripple:nth-child(4){animation-delay:1s !important}
@keyframes rippleOut{
  0%{width:52px;height:52px;opacity:0.6}
  100%{width:120px;height:120px;opacity:0}
}

.mic-label{color:rgba(167,139,250,0.5);font-size:9px;letter-spacing:1px;transition:all 0.3s}
.recording .mic-label{color:rgba(239,68,68,0.7)}

.result{
  position:absolute;bottom:130px;left:50%;transform:translateX(-50%);
  background:rgba(30,27,75,0.85);border:1px solid rgba(139,92,246,0.3);
  border-radius:10px;padding:6px 12px;font-size:11px;max-width:240px;
  text-align:center;opacity:0;transition:opacity 0.3s;z-index:60;
  color:rgba(224,212,255,0.9);
}
.result.show{opacity:1}

.ptc{position:absolute;inset:0;pointer-events:none;z-index:10}
.p{position:absolute;border-radius:50%;animation:pf linear infinite;opacity:0}
@keyframes pf{0%{opacity:0;transform:translateY(0)}15%{opacity:0.7}85%{opacity:0.7}100%{opacity:0;transform:translateY(-80px)}}

.bot{height:58px;display:flex;flex-direction:column;align-items:center;justify-content:center;flex-shrink:0}
.bot-n{color:#e0d4ff;font-size:14px;font-weight:600;letter-spacing:4px;text-shadow:0 0 10px rgba(139,92,246,0.3)}
.bot-s{color:rgba(167,139,250,0.35);font-size:9px;margin-top:2px}

.remind-btn{
  position:absolute;top:38px;left:8px;z-index:60;
  -webkit-app-region:no-drag;
  background:rgba(34,197,94,0.15);border:1px solid rgba(34,197,94,0.3);
  color:rgba(34,197,94,0.8);padding:3px 8px;border-radius:8px;
  font-size:9px;cursor:pointer;transition:all 0.2s;
}
.remind-btn:hover{background:rgba(34,197,94,0.25);color:rgba(34,197,94,1)}
</style>
</head>
<body>
<div class="ct" id="app">
<div class="bg"></div><div class="glow g1"></div><div class="glow g2"></div>
<div class="ptc" id="ptc"></div>

<div class="reminder-banner" id="reminderBanner">
  <span class="icon" id="reminderIcon">💧</span>
  <span class="text" id="reminderText">该喝水啦！</span>
  <button class="dismiss" onclick="dismissReminder()">知道了</button>
</div>

<div class="top">
  <div class="top-l">XIAO XIAO</div>
  <div class="top-r"><div class="dot"></div><button class="x" onclick="cl()">×</button></div>
</div>
<div class="bbl" id="bbl"></div>

<button class="remind-btn" onclick="manualRemind()">🍵 提醒我</button>

<div class="timer-ring" id="timerRing" onclick="manualRemind()" title="下次提醒倒计时">
  <svg viewBox="0 0 36 36">
    <circle class="bg-circle" cx="18" cy="18" r="15"/>
    <circle class="fg-circle" id="timerCircle" cx="18" cy="18" r="15"
      stroke-dasharray="94.25" stroke-dashoffset="0"/>
  </svg>
  <div class="label" id="timerLabel">45</div>
</div>

<div class="mid" id="mid">
  <div class="frame">
    <img src="__AVATAR__" alt="小晓"/>
    <div class="shine"></div>
    <div class="badge">在线</div>
  </div>

  <div class="result" id="result"></div>

  <div class="mic-area" id="micArea">
    <button class="mic-btn" id="micBtn" onclick="toggleMic()">
      <svg viewBox="0 0 24 24"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm-1-9c0-.55.45-1 1-1s1 .45 1 1v6c0 .55-.45 1-1 1s-1-.45-1-1V5zm6 6c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/></svg>
      <div class="ripple"></div>
      <div class="ripple"></div>
      <div class="ripple"></div>
    </button>
    <div class="mic-label">点击说话</div>
  </div>
</div>

<div class="bot">
  <div class="bot-n">小 晓</div>
  <div class="bot-s">AI Health Companion</div>
</div>
</div>

<script>
const pe=document.getElementById('ptc');
const pc=['rgba(99,102,241,0.25)','rgba(139,92,246,0.2)','rgba(236,72,153,0.15)'];
for(let i=0;i<10;i++){const p=document.createElement('div');p.className='p';p.style.left=Math.random()*100+'%';p.style.top=20+Math.random()*70+'%';p.style.width=(2+Math.random()*3)+'px';p.style.height=p.style.width;p.style.background=pc[Math.floor(Math.random()*pc.length)];p.style.animationDelay=Math.random()*8+'s';p.style.animationDuration=(5+Math.random()*5)+'s';pe.appendChild(p);}

const bbl=document.getElementById('bbl'),mid=document.getElementById('mid');
const micArea=document.getElementById('micArea'),micBtn=document.getElementById('micBtn');
const resultEl=document.getElementById('result');
const bannerEl=document.getElementById('reminderBanner');
const bannerIcon=document.getElementById('reminderIcon');
const bannerText=document.getElementById('reminderText');
const timerCircle=document.getElementById('timerCircle');
const timerLabel=document.getElementById('timerLabel');

let isRecording=false;
let reminderIntervalSec=45*60;
let reminderElapsed=0;
let speakingNow=false;

function show(t,d=4000){bbl.textContent=t;bbl.classList.add('show');setTimeout(()=>bbl.classList.remove('show'),d);}
async function speak(t){speakingNow=true;show(t,6000);mid.classList.add('speaking');try{await window.pywebview.api.speak(t)}catch(e){}mid.classList.remove('speaking');speakingNow=false;}
function cl(){window.pywebview.api.close();}

async function toggleMic(){
  if(isRecording)return;
  isRecording=true;
  micBtn.classList.add('recording');
  micArea.classList.add('recording');
  document.querySelector('.mic-label').textContent='聆听中...';
  resultEl.textContent='🎙️ 正在听你说话...';
  resultEl.classList.add('show');
  try{
    const text=await window.pywebview.api.listen();
    if(text){
      resultEl.textContent='你说: '+text;
      await speak('我听到了，你说：'+text);
      setTimeout(()=>resultEl.classList.remove('show'),3000);
    }else{
      resultEl.textContent='🤔 没听清';
      setTimeout(()=>resultEl.classList.remove('show'),2000);
    }
  }catch(e){
    resultEl.textContent='❌ 识别失败';
    setTimeout(()=>resultEl.classList.remove('show'),2000);
  }
  isRecording=false;
  micBtn.classList.remove('recording');
  micArea.classList.remove('recording');
  document.querySelector('.mic-label').textContent='点击说话';
}

function showReminder(icon,text){
  bannerIcon.textContent=icon;
  bannerText.textContent=text;
  bannerEl.classList.add('show');
  setTimeout(()=>dismissReminder(),8000);
}
function dismissReminder(){
  bannerEl.classList.remove('show');
  window.pywebview.api.dismiss_reminder();
}

async function manualRemind(){
  try{
    const data=await window.pywebview.api.trigger_reminder();
    if(data){
      showReminder(data.icon,data.message);
      await speak(data.message);
    }
  }catch(e){console.error(e);}
}

function updateTimer(){
  const pct=reminderElapsed/reminderIntervalSec;
  const offset=94.25*(1-pct);
  timerCircle.style.strokeDashoffset=offset;
  const remain=Math.max(0,Math.ceil((reminderIntervalSec-reminderElapsed)/60));
  timerLabel.textContent=remain;
  timerCircle.style.stroke=remain<=5?'rgba(239,68,68,0.8)':'rgba(34,197,94,0.6)';
}

setInterval(()=>{
  reminderElapsed++;
  updateTimer();
  if(reminderElapsed>=reminderIntervalSec){
    reminderElapsed=0;
    manualRemind();
  }
},1000);

document.querySelector('.frame').addEventListener('dblclick',()=>{
  const r=['你戳我干嘛！','好痒，别戳啦！','再戳我生气了哦！','哼，不理你了！'];
  speak(r[Math.floor(Math.random()*r.length)]);
});

setTimeout(()=>speak('你好，我是小晓，你的健康伴侣！我会定时提醒你喝水、站起来活动、保护眼睛哦。点击麦克风就能跟我说话～'),1500);
</script>
</body></html>"""
    return html.replace("__AVATAR__", avatar_b64)


class API:
    def __init__(self, window):
        self.window = window
        self._whisper_model = None
        self._reminder_round = 0

    def close(self):
        self.window.destroy()

    def speak(self, text):
        def _speak():
            try:
                loop = asyncio.new_event_loop()
                import edge_tts
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                    tmp = f.name
                comm = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural")
                loop.run_until_complete(comm.save(tmp))
                loop.close()
                subprocess.run(["afplay", tmp], timeout=30)
                try:
                    os.unlink(tmp)
                except:
                    pass
            except Exception as e:
                print(f"语音失败: {e}")
        threading.Thread(target=_speak, daemon=True).start()
        return True

    def _get_model(self):
        if self._whisper_model is None:
            from faster_whisper import WhisperModel
            self._whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
        return self._whisper_model

    @staticmethod
    def _find_mic():
        import re
        result = subprocess.run(
            ["ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
            capture_output=True, text=True
        )
        priority = ["AirPods", "USB Microphone", "MacBook Microphone", "Built-in"]
        devices = []
        in_audio = False
        for line in (result.stderr or "").split("\n"):
            if "AVFoundation audio devices" in line:
                in_audio = True
                continue
            if "AVFoundation video devices" in line:
                in_audio = False
                continue
            if in_audio:
                match = re.search(r'\[(\d+)\]\s+(.+)$', line)
                if match:
                    devices.append({"index": int(match.group(1)), "name": match.group(2).strip()})
        for p in priority:
            for d in devices:
                if p in d["name"]:
                    return d["index"]
        return devices[0]["index"] if devices else 0

    def listen(self):
        try:
            mic_idx = self._find_mic()
            tmp = "/tmp/xiaoxiao_voice.wav"
            subprocess.run(
                ["ffmpeg", "-f", "avfoundation", "-i", f":{mic_idx}",
                 "-t", "5", "-ar", "16000", "-ac", "1", "-y", tmp],
                capture_output=True, timeout=10
            )
            model = self._get_model()
            segments, info = model.transcribe(tmp, language="zh", beam_size=5, vad_filter=True)
            text = "".join(seg.text for seg in segments).strip()
            return text if text else ""
        except Exception as e:
            print(f"语音识别失败: {e}")
            return ""

    # ─── 健康提醒 API ───
    def trigger_reminder(self):
        """触发一次健康提醒，拍照+语音+记录"""
        import random

        # 轮转类型
        rtype = REMINDER_TYPES[self._reminder_round % len(REMINDER_TYPES)]
        self._reminder_round += 1

        msg = random.choice(rtype["messages"])

        # 拍照
        photo_path = capture_photo()

        # 记录
        log_reminder(rtype["key"], msg, photo_path)

        return {"icon": rtype["icon"], "message": msg}

    def dismiss_reminder(self):
        """用户确认提醒"""
        return True


def main():
    avatar_b64 = get_avatar_b64()
    html = build_html(avatar_b64)

    window = webview.create_window(
        title='小晓健康伴侣',
        html=html,
        width=300,
        height=500,
        x=100,
        y=50,
        frameless=True,
        easy_drag=True,
        on_top=True,
        resizable=True,
        min_size=(260, 420),
    )
    api = API(window)
    window.expose(api.close, api.speak, api.listen,
                  api.trigger_reminder, api.dismiss_reminder)
    webview.start(debug=False)


if __name__ == "__main__":
    main()
