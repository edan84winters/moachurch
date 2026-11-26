#!/usr/bin/env python3
"""제63차 공개사례특강 홍보 쇼츠(1080x1920, 30fps) 생성 스크립트.

필요: Pillow, ffmpeg, 나눔 폰트(apt install fonts-nanum fonts-nanum-extra)
사용: python3 make_kapca63_short.py [출력.mp4]
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
POSTER = Image.open(HERE / "kapca63_poster.png").convert("RGB")
OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "kapca63_short.mp4")

W, H, FPS = 1080, 1920, 30
FONT_DIR = Path("/usr/share/fonts/truetype/nanum")
GREEN = (46, 74, 46)
DARK = (40, 34, 30)
RED = (170, 40, 40)
CREAM = (246, 240, 230)


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_HOOK = font("NanumSquareEB.ttf", 78)
F_BIG = font("NanumSquareEB.ttf", 92)
F_MID = font("NanumSquareB.ttf", 56)
F_SMALL = font("NanumSquareR.ttf", 40)
F_TAG = font("NanumSquareB.ttf", 42)

# 배경: 포스터를 크게 확대해 흐리게 + 크림색 덮기
_bg = POSTER.resize((W, int(W * POSTER.height / POSTER.width) * 2 // 1), Image.LANCZOS)
_bg = _bg.resize((int(H * POSTER.width / POSTER.height) + 400, H + 200), Image.LANCZOS)
_bg = _bg.crop(((_bg.width - W) // 2, 100, (_bg.width - W) // 2 + W, 100 + H))
_bg = _bg.filter(ImageFilter.GaussianBlur(28))
BG = Image.blend(_bg, Image.new("RGB", (W, H), CREAM), 0.55)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


_crop_cache = {}


def poster_crop(box, width):
    key = (box, width)
    if key not in _crop_cache:
        c = POSTER.crop(box)
        h = int(width * c.height / c.width)
        c = c.resize((width, h), Image.LANCZOS).filter(
            ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        _crop_cache[key] = c
    return _crop_cache[key]


def paste_card(frame, img, cx, cy, scale=1.0, radius=36, alpha=1.0):
    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.BILINEAR)
    x, y = int(cx - img.width / 2), int(cy - img.height / 2)
    # 그림자
    sh = Image.new("L", (img.width + 80, img.height + 80), 0)
    ImageDraw.Draw(sh).rounded_rectangle((40, 50, img.width + 40, img.height + 50), radius, fill=int(90 * alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    frame.paste((60, 45, 30), (x - 40, y - 40), sh)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=int(255 * alpha))
    frame.paste(img, (x, y), mask)
    return y, y + img.height


def text_c(draw, y, text, f, fill, appear=1.0, slide=40, spacing=18, stroke=0, stroke_fill=None):
    """가운데 정렬 텍스트. appear(0..1)로 페이드+슬라이드업."""
    a = ease(appear)
    if a <= 0:
        return
    yy = y + (1 - a) * slide
    col = tuple(int(c * a + 246 * (1 - a)) for c in fill)  # 크림 배경 쪽으로 페이드
    draw.multiline_text((W / 2, yy), text, font=f, fill=col, anchor="ma", align="center",
                        spacing=spacing, stroke_width=stroke, stroke_fill=stroke_fill)


def pill(draw, y, text, f, bg, fg, appear=1.0):
    a = ease(appear)
    if a <= 0:
        return
    tw = draw.textlength(text, font=f)
    pw, ph = tw + 70, f.size + 34
    x0 = W / 2 - pw / 2
    yy = y + (1 - a) * 30
    bgc = tuple(int(c * a + 246 * (1 - a)) for c in bg)
    draw.rounded_rectangle((x0, yy, x0 + pw, yy + ph), ph / 2, fill=bgc)
    draw.text((W / 2, yy + ph / 2), text, font=f, fill=fg, anchor="mm")


# ---------------- 장면 ----------------
def s_hook(fr, d, t, dur):
    img = poster_crop((15, 198, 545, 346), 1000)
    paste_card(fr, img, W / 2, 1000, scale=1.0 + 0.10 * t / dur)
    text_c(d, 330, "청소년이 성 고민을\n털어놓을 때,", F_HOOK, DARK, appear=t / 0.5)
    text_c(d, 1330, "상담자는 어떻게\n반응해야 할까요?", F_HOOK, RED, appear=(t - 0.9) / 0.5)


def s_title(fr, d, t, dur):
    pill(d, 380, "제63차 공개사례특강", F_TAG, GREEN, (255, 255, 255), appear=t / 0.4)
    img = poster_crop((95, 45, 440, 186), 980)
    paste_card(fr, img, W / 2, 920, scale=0.94 + 0.08 * ease(t / dur))
    text_c(d, 1300, "2026년 마지막\n공개사례특강", F_MID, GREEN, appear=(t - 0.6) / 0.5)


def s_desc(fr, d, t, dur):
    text_c(d, 360, "이런 걸 다룹니다", F_MID, GREEN, appear=t / 0.4)
    items = ["발달 과정의 다양한 성 고민", "심리적 이슈 이해", "현장에서 효과적인 상담적 개입", "실제 사례 함께 살펴보기"]
    for i, s in enumerate(items):
        a = ease((t - 0.5 - i * 0.45) / 0.4)
        if a <= 0:
            continue
        y = 600 + i * 170 + (1 - a) * 30
        col = GREEN if i < 3 else RED
        d.rounded_rectangle((130, y, 950, y + 120), 60, fill=(255, 252, 246), outline=col, width=4)
        d.text((W / 2, y + 60), s, font=F_MID if len(s) < 14 else font("NanumSquareB.ttf", 48),
               fill=col, anchor="mm")


def s_super(fr, d, t, dur):
    pill(d, 420, "슈퍼바이저", F_TAG, GREEN, (255, 255, 255), appear=t / 0.4)
    text_c(d, 760, "여한구 교수", font("NanumSquareEB.ttf", 120), DARK, appear=(t - 0.4) / 0.5)
    text_c(d, 940, "수도국제대학원대학교 부총장", F_MID, GREEN, appear=(t - 0.8) / 0.5)


def s_info(fr, d, t, dur):
    text_c(d, 360, "일정 안내", F_MID, GREEN, appear=t / 0.4)
    rows = [("일시", "12월 18일(금)", "19:00 ~ 21:00"),
            ("방식", "ZOOM 온라인", "어디서나 참여"),
            ("비용", "회원 3만원", "비회원 4만원")]
    for i, (lab, a1, a2) in enumerate(rows):
        a = ease((t - 0.3 - i * 0.6) / 0.45)
        if a <= 0:
            continue
        y = 520 + i * 330 + (1 - a) * 40
        d.rounded_rectangle((110, y, 970, y + 280), 40, fill=(255, 252, 246), outline=GREEN, width=4)
        d.rounded_rectangle((150, y + 95, 330, y + 185), 45, fill=GREEN)
        d.text((240, y + 140), lab, font=F_TAG, fill=(255, 255, 255), anchor="mm")
        d.text((370, y + 100), a1, font=font("NanumSquareEB.ttf", 64), fill=DARK, anchor="lm")
        d.text((372, y + 190), a2, font=F_MID, fill=GREEN if i < 2 else RED, anchor="lm")


def s_event(fr, d, t, dur):
    pill(d, 380, "연말 특별이벤트", F_TAG, RED, (255, 255, 255), appear=t / 0.4)
    img = poster_crop((28, 620, 532, 748), 1000)
    wob = math.sin(t * 14) * 0.012 * max(0, 1 - t / 1.2)
    paste_card(fr, img, W / 2, 820, scale=1.0 + wob + 0.03 * t / dur)
    text_c(d, 1120, "참여자 대상\n선물추첨!", F_BIG, RED, appear=(t - 0.5) / 0.5)
    # 반짝이
    for i, (sx, sy) in enumerate([(170, 560), (900, 600), (220, 1080), (880, 1060), (540, 520)]):
        ph = (t * 2.2 + i * 0.37) % 1.0
        r = 22 * math.sin(math.pi * ph)
        if r > 2:
            d.polygon([(sx, sy - r), (sx + r * .3, sy - r * .3), (sx + r, sy), (sx + r * .3, sy + r * .3),
                       (sx, sy + r), (sx - r * .3, sy + r * .3), (sx - r, sy), (sx - r * .3, sy - r * .3)],
                      fill=(230, 170, 40))


def s_outro(fr, d, t, dur):
    text_c(d, 300, "지금 신청하세요!", F_BIG, GREEN, appear=t / 0.4)
    img = poster_crop((0, 0, POSTER.width, POSTER.height), 720)
    paste_card(fr, img, W / 2, 935, scale=0.96 + 0.04 * ease(t / dur), radius=24)
    a = (t - 0.6) / 0.4
    pulse = 1 + 0.03 * math.sin(t * 6) if t > 1.2 else 1
    if a > 0:
        f = font("NanumSquareEB.ttf", int(52 * pulse))
        d.rounded_rectangle((120, 1500, 960, 1610), 55, fill=GREEN)
        d.text((W / 2, 1555), "신청 링크는 프로필 · 고정 댓글", font=f, fill=(255, 255, 255), anchor="mm")
    text_c(d, 1650, "한국예술심리상담협회", F_SMALL, DARK, appear=(t - 0.9) / 0.4)


SCENES = [(s_hook, 3.2), (s_title, 3.0), (s_desc, 4.2), (s_super, 3.0),
          (s_info, 4.2), (s_event, 3.2), (s_outro, 4.0)]
XFADE = 0.3


def render(scene, t, dur):
    fr = BG.copy()
    scene(fr, ImageDraw.Draw(fr), t, dur)
    return fr


def frames():
    prev_last = None
    for idx, (scene, dur) in enumerate(SCENES):
        n = int(round(dur * FPS))
        for i in range(n):
            t = i / FPS
            fr = render(scene, t, dur)
            if prev_last is not None and t < XFADE:
                fr = Image.blend(prev_last, fr, ease(t / XFADE))
            yield fr
        prev_last = render(scene, (n - 1) / FPS, dur)


def main():
    total = sum(d for _, d in SCENES)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-t", f"{total}", "-i", "anullsrc=r=44100:cl=stereo",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in frames():
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    p.wait()
    print("saved", OUT, f"{total:.1f}s")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        # 각 장면 중간 프레임을 한 장으로
        thumbs = []
        for scene, dur in SCENES:
            thumbs.append(render(scene, dur * 0.85, dur).resize((360, 640)))
        sheet = Image.new("RGB", (360 * len(thumbs), 640), "white")
        for i, th in enumerate(thumbs):
            sheet.paste(th, (i * 360, 0))
        sheet.save(sys.argv[2])
    else:
        main()
