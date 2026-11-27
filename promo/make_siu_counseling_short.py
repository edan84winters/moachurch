#!/usr/bin/env python3
"""수도국제대학원대학교 상담복지학과 신·편입생 모집 쇼츠(1080x1920, 30fps) 생성 스크립트.

필요: Pillow, ffmpeg, 나눔 폰트(apt install fonts-nanum fonts-nanum-extra)
사용: python3 make_siu_counseling_short.py [출력.mp4]
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
POSTER = Image.open(HERE / "siu_counseling_poster.png").convert("RGB")
OUT = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "siu_counseling_short.mp4")

W, H, FPS = 1080, 1920, 30
FONT_DIR = Path("/usr/share/fonts/truetype/nanum")
GREEN = (22, 45, 100)  # 네이비
LEAF = (70, 130, 30)
DARK = (40, 34, 30)
RED = (200, 90, 20)  # 주황 강조
CREAM = (244, 244, 246)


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
def card_list(d, t, y0, items, gap=150, h=115, start=0.4, step=0.35, fs=50, color=None):
    for i, s in enumerate(items):
        a = ease((t - start - i * step) / 0.4)
        if a <= 0:
            continue
        y = y0 + i * gap + (1 - a) * 30
        col = color or GREEN
        d.rounded_rectangle((120, y, 960, y + h), h / 2, fill=(255, 255, 255), outline=col, width=4)
        d.text((W / 2, y + h / 2), s, font=font("NanumSquareB.ttf", fs), fill=col, anchor="mm")


def s_hook(fr, d, t, dur):
    img = poster_crop((40, 38, 318, 205), 1000)
    paste_card(fr, img, W / 2, 960, scale=1.0 + 0.06 * t / dur)
    text_c(d, 330, "마음을 이해하고,\n사람과 사회를 잇는", F_HOOK, DARK, appear=t / 0.5)
    text_c(d, 1330, "상담·복지 전문가", F_BIG, RED, appear=(t - 0.9) / 0.5)
    text_c(d, 1460, "여기서 시작하세요", F_MID, GREEN, appear=(t - 1.4) / 0.5)


def s_title(fr, d, t, dur):
    pill(d, 380, "수도국제대학원대학교", F_TAG, GREEN, (255, 255, 255), appear=t / 0.4)
    text_c(d, 640, "상담복지학과", font("NanumSquareEB.ttf", 140), DARK, appear=(t - 0.2) / 0.5)
    a = ease((t - 0.7) / 0.5)
    if a > 0:
        y = 880 + (1 - a) * 30
        d.rounded_rectangle((150, y, 930, y + 150), 40, fill=GREEN)
        d.text((W / 2, y + 75), "신·편입생 모집", font=font("NanumSquareEB.ttf", 84), fill=(255, 220, 60), anchor="mm")
    text_c(d, 1140, "상담과 복지의 융합으로\n개인의 회복과 사회적 변화를\n함께 만들어갑니다", F_MID, DARK, appear=(t - 1.3) / 0.5)


def s_master(fr, d, t, dur):
    pill(d, 360, "석사과정", F_TAG, GREEN, (255, 255, 255), appear=t / 0.4)
    card_list(d, t, 520, ["리더십코칭전공 (월)", "통합예술치료전공 (토)", "상담심리전공 (토)", "정신분석심리전공 (토)"], gap=175)
    text_c(d, 1260, "전공별 주 1회 수업", F_MID, RED, appear=(t - 2.0) / 0.5)


def s_doctor(fr, d, t, dur):
    pill(d, 360, "박사과정 (Ph.D. · D.C.)", F_TAG, LEAF, (255, 255, 255), appear=t / 0.4)
    card_list(d, t, 560, ["통합예술치료전공 (화)", "상담심리전공 (토)", "정신분석심리전공 (토)"], gap=190, color=LEAF)
    text_c(d, 1180, "석·박사 연계강의로\n연구와 실천을 함께", F_MID, DARK, appear=(t - 1.6) / 0.5)


def s_cert(fr, d, t, dur):
    text_c(d, 340, "취득 가능한 자격증", F_MID, DARK, appear=t / 0.4)
    def col(x0, title, items, c, start):
        a = ease((t - start) / 0.4)
        if a <= 0:
            return
        d.rounded_rectangle((x0, 470, x0 + 400, 560), 45, fill=c)
        d.text((x0 + 200, 515), title, font=F_TAG, fill=(255, 255, 255), anchor="mm")
        for i, s in enumerate(items):
            b = ease((t - start - 0.2 - i * 0.2) / 0.35)
            if b <= 0:
                continue
            y = 600 + i * 120 + (1 - b) * 20
            d.rounded_rectangle((x0, y, x0 + 400, y + 100), 24, fill=(255, 255, 255), outline=c, width=3)
            d.text((x0 + 200, y + 50), s, font=font("NanumSquareB.ttf", 40), fill=c, anchor="mm")
    col(120, "국가자격증", ["임상심리사", "청소년상담사", "사회복지사"], GREEN, 0.3)
    col(560, "민간자격증", ["미술심리상담사", "색채심리상담사", "음악치료심리상담사", "동작치료심리상담사", "놀이치료심리상담사"], LEAF, 0.9)
    text_c(d, 1300, "상담센터 · 복지기관 · 학교 · 의료", F_MID, DARK, appear=(t - 2.4) / 0.5)


def s_scholar(fr, d, t, dur):
    pill(d, 380, "장학특전", F_TAG, RED, (255, 255, 255), appear=t / 0.4)
    text_c(d, 540, "석사과정 신입생\n특별장학금", F_HOOK, GREEN, appear=(t - 0.2) / 0.5)
    text_c(d, 800, "교사 · 공무원 · 군인 · 목회자 등", F_MID, DARK, appear=(t - 0.6) / 0.5)
    a = ease((t - 1.0) / 0.4)
    if a > 0:
        sc = 1 + 0.25 * (1 - a) + 0.02 * math.sin(t * 6)
        f = font("NanumSquareEB.ttf", int(230 * sc))
        d.text((W / 2, 1100), "30%", font=f, fill=RED, anchor="mm", stroke_width=6, stroke_fill=(255, 255, 255))
    text_c(d, 1260, "1학기 등록금 지급", F_BIG, DARK, appear=(t - 1.4) / 0.5)


def s_sched(fr, d, t, dur):
    text_c(d, 340, "전기 모집 일정", F_MID, DARK, appear=t / 0.4)
    rows = [("수시", "원서접수 ~ 12월 7일(월)", "전형 12월 9일(수) 10:00"),
            ("정시", "원서접수 ~ 1월 25일(월)", "전형 1월 27일(수) 10:00")]
    for i, (lab, a1, a2) in enumerate(rows):
        a = ease((t - 0.3 - i * 0.6) / 0.45)
        if a <= 0:
            continue
        y = 480 + i * 330 + (1 - a) * 40
        c = RED if i == 0 else GREEN
        d.rounded_rectangle((90, y, 990, y + 280), 40, fill=(255, 255, 255), outline=c, width=5)
        d.rounded_rectangle((125, y + 95, 285, y + 185), 45, fill=c)
        d.text((205, y + 140), lab, font=F_TAG, fill=(255, 255, 255), anchor="mm")
        d.text((315, y + 95), a1, font=font("NanumSquareEB.ttf", 48), fill=DARK, anchor="lm")
        d.text((317, y + 190), a2, font=font("NanumSquareB.ttf", 42), fill=c, anchor="lm")
    text_c(d, 1180, "전형방법: 서류심사 및 면접", F_MID, GREEN, appear=(t - 1.6) / 0.5)
    a = (t - 2.1) / 0.4
    if a > 0:
        pulse = 1 + 0.04 * math.sin(t * 7)
        d.rounded_rectangle((170, 1300, 910, 1410), 55, fill=RED)
        d.text((W / 2, 1355), "수시 마감 임박!", font=font("NanumSquareEB.ttf", int(60 * pulse)), fill=(255, 255, 255), anchor="mm")


def s_outro(fr, d, t, dur):
    text_c(d, 300, "입학상담 · 문의", F_MID, DARK, appear=t / 0.4)
    img = poster_crop((640, 845, 765, 1000), 340)
    paste_card(fr, img, W / 2, 640, scale=0.97 + 0.03 * ease(t / dur), radius=170)
    text_c(d, 880, "상담복지학과 학과장", F_MID, GREEN, appear=(t - 0.3) / 0.4)
    text_c(d, 960, "박경화 교수", F_BIG, DARK, appear=(t - 0.5) / 0.4)
    a = (t - 0.8) / 0.4
    if a > 0:
        pulse = 1 + 0.03 * math.sin(t * 6) if t > 1.4 else 1
        d.rounded_rectangle((110, 1140, 970, 1270), 65, fill=GREEN)
        d.text((W / 2, 1205), "010-9470-8731", font=font("NanumSquareEB.ttf", int(76 * pulse)), fill=(255, 255, 255), anchor="mm")
    logo = poster_crop((75, 1040, 385, 1110), 700)
    if t > 1.2:
        paste_card(fr, logo, W / 2, 1420, radius=20, alpha=ease((t - 1.2) / 0.4))
    text_c(d, 1530, "서울 관악구 남부순환로 1548 · 02-839-0388", F_SMALL, DARK, appear=(t - 1.5) / 0.4)


SCENES = [(s_hook, 3.2), (s_title, 3.4), (s_master, 3.8), (s_doctor, 3.4),
          (s_cert, 4.0), (s_scholar, 3.6), (s_sched, 4.2), (s_outro, 4.6)]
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
