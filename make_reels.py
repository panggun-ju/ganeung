"""자막 믹서 타이핑 릴스 생성기 (1080x1920, 일정 속도).
index.html 의 매칭/자르기 규칙을 그대로 옮겼다.
실행: python make_reels.py  ->  typing_reels.mp4
"""
import math, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).parent
FPS = 30
W, H = 1080, 1920
BG, PANEL, LINE, FG, DIM, ACC = (22, 23, 26), (32, 34, 39), (51, 54, 61), (233, 233, 236), (154, 156, 163), (242, 169, 59)
FONT = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"

SOURCES = [
    dict(file="호모사피엔스.png", name="호모사피엔스", chars="현생 인류인 호모 사피엔스",
         cuts=[145,184,226,232,270,310,359,359,403,452,458,507,551,596,646], tt=360, tb=398),
    dict(file="동물.png", name="동물", chars="심지어 동물과도 가능!",
         cuts=[174,222,269,316,324,372,424,459,498,504,562,604,624], tt=355, tb=400),
    dict(file="암컷.jpg", name="암컷", chars="이건 제대로 된 암컷이다..!",
         cuts=[44,92,142,150,201,246,298,305,358,365,417,462,507,556,569,584,602], tt=407, tb=451),
]
TEXT_H = 44

# ── 시퀀스: (타입, 값) — "t" 는 한 글자씩 타이핑, "b" 는 뭉치 버튼 클릭
SEQ = [
    ([("b", "이건"), ("t", " "), ("b", "제대로"), ("t", " "), ("b", "된"), ("t", " 호모 사피엔스다..!")], 1.8),
    ("FILL_GANEUNG", 1.0),   # 가능! 을 결과 이미지가 화면 가로를 채울 때까지 연타 (아래에서 개수 계산)
    ([("b", "이건"), ("t", " 사이다..! "), ("b", "가능!")], 1.0),
    ([("b", "이건"), ("t", " "), ("b", "제대로"), ("t", " "), ("b", "된"), ("t", " 인생이다..!")], 1.2),
    ([("b", "호모"), ("t", "도 가능!")], 1.2),
    ([("b", "동물과도"), ("t", " "), ("b", "가능!")], 1.2),
    ([("b", "호모"), ("t", "!"), ("b", "가능!"), ("b", "호모"), ("t", "!"), ("b", "가능!"),
      ("b", "호모"), ("t", "!가능..!")], 1.8),
]
T_CHAR, T_BTN, T_CLEAR, T_LEAD = 0.07, 0.12, 0.25, 0.4

# ── 소스 준비
for s in SOURCES:
    s["img"] = Image.open(HERE / s["file"]).convert("RGB")
    s["list"] = list(s["chars"])
    s["k"] = TEXT_H / (s["tb"] - s["tt"])
ABOVE = min(s["tt"] * s["k"] for s in SOURCES)
BELOW = min((s["img"].height - s["tb"]) * s["k"] for s in SOURCES)
LH = round(ABOVE + TEXT_H + BELOW)


def rng(n, seed=0):
    x = math.sin(seed * 7919 + n * 104729 + 1) * 10000
    return x - math.floor(x)


def plan(raw):
    q = [c for c in raw if not c.isspace()]
    N = len(q)
    opts = [[] for _ in range(N)]
    for i in range(N):
        for si, s in enumerate(SOURCES):
            L = s["list"]
            for p in range(len(L)):
                if L[p] != q[i]:
                    continue
                n, pp = 0, p
                while pp < len(L) and i + n < N:
                    if L[pp] == " ":
                        pp += 1; continue
                    if L[pp] != q[i + n]:
                        break
                    n += 1; pp += 1
                    opts[i].append(dict(si=si, start=p, end=pp, n=n))
    INF = 10**9
    f = [INF] * (N + 1); f[N] = 0
    for i in range(N - 1, -1, -1):
        if not opts[i]:
            f[i] = f[i + 1]; continue
        for o in opts[i]:
            f[i] = min(f[i], 1 + f[i + o["n"]])
    segs, i, prev, t = [], 0, None, 0
    while i < N:
        if not opts[i]:
            i += 1; continue
        pool = [o for o in opts[i] if 1 + f[i + o["n"]] == f[i]]
        mx = max(o["n"] for o in pool)
        pool = [o for o in pool if o["n"] == mx]
        other = [o for o in pool if o["si"] != prev]
        if other:
            pool = other
        pick = pool[int(rng(t) * len(pool))]; t += 1
        segs.append(pick); prev = pick["si"]; i += pick["n"]
    return segs


_cache = {}
def compose(raw):
    if raw in _cache:
        return _cache[raw]
    segs = plan(raw)
    pieces = []
    for idx, sg in enumerate(segs):
        s = SOURCES[sg["si"]]
        x0, x1 = s["cuts"][sg["start"]], s["cuts"][sg["end"]]
        bx0, bx1 = x0, x1
        if idx == 0 and sg["start"] == 0: x0 = 0
        if idx == len(segs) - 1 and sg["end"] == len(s["list"]): x1 = s["img"].width
        pieces.append(dict(s=s, x0=x0, x1=x1, bx0=bx0, bx1=bx1))
    pieces = [p for p in pieces if p["x1"] > p["x0"]]
    if pieces:
        maxW = LH * max(p["s"]["img"].width / p["s"]["img"].height for p in pieces)
        excess = sum((p["x1"] - p["x0"]) * p["s"]["k"] for p in pieces) - maxW
        if excess > 0:
            a, b = pieces[0], pieces[-1]
            roomL = (a["bx0"] - a["x0"]) * a["s"]["k"]; roomR = (b["x1"] - b["bx1"]) * b["s"]["k"]
            tL = min(roomL, excess / 2); tR = min(roomR, excess - tL); tL = min(roomL, excess - tR)
            a["x0"] += tL / a["s"]["k"]; b["x1"] -= tR / b["s"]["k"]
    tw = sum(round((p["x1"] - p["x0"]) * p["s"]["k"]) for p in pieces)
    if not tw:
        _cache[raw] = None; return None
    out = Image.new("RGB", (tw, LH)); x = 0
    for p in pieces:
        s, k = p["s"], p["s"]["k"]
        dw = round((p["x1"] - p["x0"]) * k)
        sy = s["tt"] - ABOVE / k
        piece = s["img"].resize((dw, LH), Image.LANCZOS, box=(p["x0"], sy, p["x1"], sy + LH / k))
        out.paste(piece, (x, 0)); x += dw
    _cache[raw] = out
    return out


# ── UI 그리기
f_in = ImageFont.truetype(FONT, 64)
f_btn = ImageFont.truetype(FONT_B, 46)
BTN_ROWS = [s["chars"].split(" ") for s in SOURCES]
BTN_Y0, BTN_H, BTN_GAP_X, BTN_GAP_Y, BTN_PAD = 330, 92, 18, 26, 34
btn_rects = {}
y = BTN_Y0
for r, words in enumerate(BTN_ROWS):
    widths = [f_btn.getlength(w) + BTN_PAD * 2 for w in words]
    total = sum(widths) + BTN_GAP_X * (len(words) - 1)
    x = (W - total) / 2
    for w, bw in zip(words, widths):
        btn_rects[(r, w)] = (x, y, x + bw, y + BTN_H); x += bw + BTN_GAP_X
    y += BTN_H + BTN_GAP_Y
BTN_ROW_OF = {w: r for r, ws in enumerate(BTN_ROWS) for w in ws}

IMG_BOX = (20, 980, 1060, 1880)   # 아래 절반 영역


def frame(text, pressed, caret_on):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # 입력칸
    bx = (40, 150, 1040, 280)
    d.rounded_rectangle(bx, 22, fill=PANEL, outline=ACC, width=5)
    font = f_in; size = 64
    while font.getlength(text) > bx[2] - bx[0] - 80 and size > 30:
        size -= 2; font = ImageFont.truetype(FONT, size)
    tx, ty = bx[0] + 38, (bx[1] + bx[3]) / 2
    if text:
        d.text((tx, ty), text, font=font, fill=FG, anchor="lm")
    else:
        d.text((tx, ty), "예: 호모 사피엔스도 가능!", font=font, fill=(110, 112, 118), anchor="lm")
    if caret_on:
        cx = tx + font.getlength(text) + 4
        d.rectangle((cx, ty - size * 0.55, cx + 4, ty + size * 0.55), fill=FG)
    # 버튼
    for (r, w), (x0, y0, x1, y1) in btn_rects.items():
        on = pressed == w
        d.rounded_rectangle((x0, y0, x1, y1), BTN_H / 2, fill=ACC if on else PANEL,
                            outline=ACC if on else LINE, width=3)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), w, font=f_btn, fill=(26, 18, 0) if on else FG, anchor="mm")
    # 아래 절반: 결과 이미지
    d.rectangle((0, 960, W, H), fill=(0, 0, 0))
    res = compose(text)
    if res is not None:
        bw, bh = IMG_BOX[2] - IMG_BOX[0], IMG_BOX[3] - IMG_BOX[1]
        sc = min(bw / res.width, bh / res.height)
        rw, rh = round(res.width * sc), round(res.height * sc)
        im.paste(res.resize((rw, rh), Image.LANCZOS),
                 (IMG_BOX[0] + (bw - rw) // 2, IMG_BOX[1] + (bh - rh) // 2))
    return im


# 가능! 연타 개수: 결과 비율이 이미지 영역 비율(가로/세로)에 닿을 때까지
_box_ratio = (IMG_BOX[2] - IMG_BOX[0]) / (IMG_BOX[3] - IMG_BOX[1])
for i, (steps, hold) in enumerate(SEQ):
    if steps == "FILL_GANEUNG":
        n = 1
        while n < 20:
            r = compose("가능!" * n)
            if r.width / r.height >= _box_ratio:
                break
            n += 1
        SEQ[i] = ([("b", "가능!")] * n, hold)
        print("가능! x", n)

# ── 타임라인: (시작시간, 텍스트, 누른 버튼)
clicks = []  # (시간, 종류) — 타이핑 소리용
t = T_LEAD
timeline = [(0.0, "", None)]
for steps, hold in SEQ:
    text = ""
    for kind, val in steps:
        if kind == "b":
            text += val
            timeline.append((t, text, val)); clicks.append((t, "btn")); t += T_BTN
            timeline.append((t, text, None))
        else:
            for ch in val:
                text += ch
                timeline.append((t, text, None)); clicks.append((t, "key")); t += T_CHAR
    t += hold
    timeline.append((t, "", None)); clicks.append((t, "clear")); t += T_CLEAR
DUR = t

def state_at(tt):
    cur = timeline[0]; last_change = 0.0
    for ev in timeline:
        if ev[0] <= tt:
            if ev[1] != cur[1]: last_change = ev[0]
            cur = ev
        else:
            break
    return cur[1], cur[2], last_change


# ── 타이핑 소리: 짧은 클릭음을 직접 합성 (아주 작게)
import numpy as np, wave, tempfile
SR, GAIN = 48000, 0.07          # GAIN: 최대 음량 (1.0 = 꽉 찬 소리). 더 작게/크게는 여기서
rs = np.random.default_rng(7)
def click(kind):
    n = int(SR * (0.03 if kind == "key" else 0.05)); tt_ = np.arange(n) / SR
    if kind == "key":       # 가벼운 키보드 '탁'
        x = np.diff(rs.standard_normal(n + 1)) * np.exp(-tt_ / 0.0035)
        x += 0.4 * np.sin(2 * np.pi * rs.uniform(2600, 3400) * tt_) * np.exp(-tt_ / 0.002)
    else:                   # 버튼/지우기는 조금 낮고 둥근 '톡'
        x = np.convolve(rs.standard_normal(n), np.ones(6) / 6, "same") * np.exp(-tt_ / 0.006)
        x += 0.8 * np.sin(2 * np.pi * (260 if kind == "btn" else 200) * tt_) * np.exp(-tt_ / 0.01)
    x /= np.abs(x).max()
    return x * rs.uniform(0.75, 1.0) * (0.8 if kind == "clear" else 1.0)
audio = np.zeros(int(SR * DUR))
for ct, kind in clicks:
    c = click(kind); i0 = int(ct * SR); audio[i0:i0 + len(c)] += c[:len(audio) - i0]
audio = np.clip(audio * GAIN, -1, 1)
wav_path = pathlib.Path(tempfile.gettempdir()) / "typing_reels_clicks.wav"
with wave.open(str(wav_path), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((audio * 32767).astype("<i2").tobytes())

out = HERE / "typing_reels.mp4"
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav_path),
                       "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                       "-c:a", "aac", "-strict", "-2", "-b:a", "128k", "-shortest",
                       "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
nf = round(DUR * FPS)
for i in range(nf):
    tt = i / FPS
    text, pressed, lc = state_at(tt)
    caret = (tt - lc) < 0.5 or int((tt - lc) / 0.5) % 2 == 0
    ff.stdin.write(frame(text, pressed, caret).tobytes())
ff.stdin.close(); ff.wait()
print(f"{out.name}: {DUR:.1f}s, {nf} frames")
