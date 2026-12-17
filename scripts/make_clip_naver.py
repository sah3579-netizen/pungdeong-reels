"""네이버 클립 전용판: 완성/인스타/NNN_IG.mp4 를 ending 시작(plan shots 합)까지 자르고 2.2초 끝 카드(블로그 안내)를 붙임.
사용: python3 scripts/make_clip_naver.py NNN [plan파일명]   → clip_naver/NNN.mp4  (설명 NNN.txt 는 따로 씀)
쿠팡 링크·'프로필 링크' 말 없음. 12/10 처음, 12/13 scripts 로 옮김."""
import subprocess, sys, json, glob
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = Path(__file__).resolve().parent.parent
n = sys.argv[1]
pd = Path(sorted(glob.glob(str(R / "projects" / f"{n}_*")))[0])
pl = pd / (sys.argv[2] if len(sys.argv) > 2 else sorted(p.name for p in pd.glob("plan_v*.json"))[-1])
T = sum(s["dur"] for s in json.load(open(pl, encoding="utf-8"))["shots"])
src = R / "완성" / "인스타" / f"{n}_IG.mp4"
# 12/16 사용자 '먼가 잘려있어': 자르는 곳(T) 바로 앞에서 새 문장('남은 방은…')이 시작되면 그 문장 앞 쉼에서 소리를 끝냄
import re as _re
_nar = pd / (json.load(open(pl, encoding="utf-8")).get("audio") or "narration_esther_f.mp3")   # 12/17: plan 의 audio 기준
if not _nar.exists(): _nar = pd / "narration_esther.mp3"
TA = T
if _nar.exists():
    _o = subprocess.run(["ffmpeg", "-i", str(_nar), "-af", "silencedetect=n=-35dB:d=0.15", "-f", "null", "-"], capture_output=True, text=True).stderr
    _ss = [float(x) for x in _re.findall(r"silence_start: ([\d.]+)", _o)]; _se = [float(x) for x in _re.findall(r"silence_end: ([\d.]+)", _o)]
    for a, b in zip(_ss, _se):
        if b < T and T - b < 1.5: TA = a + 0.15
    print(f"소리 끝 {TA:.2f}초 (영상 {T:.2f}초)")
F = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
font = lambda s: ImageFont.truetype(F, s, index=1)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(T - 0.3), "-i", str(src), "-frames:v", "1", "/tmp/clip_last.png"], check=True)
im = Image.open("/tmp/clip_last.png").convert("RGB").resize((1080, 1920)).filter(ImageFilter.GaussianBlur(40))
im = Image.alpha_composite(im.convert("RGBA"), Image.new("RGBA", im.size, (0, 0, 0, 150)))
d = ImageDraw.Draw(im)
def c(y, t, s, fill):
    f = font(s); w = d.textlength(t, font=f); d.text(((1080 - w) / 2, y), t, font=f, fill=fill)
c(700, "가격표·예약 링크는", 72, "white"); c(800, "블로그 글에 정리했어요", 72, (255, 214, 120)); c(1000, "▼ 화면 아래 블로그 버튼", 56, "white")
im.convert("RGB").save("/tmp/clip_card.png")
out = R / "clip_naver" / f"{n}.mp4"; out.parent.mkdir(exist_ok=True)
# 12/16 사용자 '그러자': 끝 카드에 짧은 낭독(assets/clip_card_voice.mp3, 모든 편 공통)
VO = R / "assets" / "clip_card_voice.mp3"
CD = 2.2
if VO.exists():
    _d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VO)], capture_output=True, text=True).stdout.strip())
    CD = max(2.2, round(_d + 0.6, 2))
fc = (f"[0:v]trim=0:{T},setpts=PTS-STARTPTS,fps=30,scale=1080:1920,format=yuv420p[v0];"
      f"[1:v]fps=30,scale=1080:1920,format=yuv420p,trim=0:{CD},setpts=PTS-STARTPTS[v1];"
      f"[0:a]atrim=0:{TA},asetpts=PTS-STARTPTS,afade=t=out:st={TA-0.3}:d=0.3,apad=whole_dur={T},aformat=sample_rates=44100:channel_layouts=stereo[a0];")
ins = ["-i", str(src), "-loop", "1", "-t", str(CD), "-i", "/tmp/clip_card.png", "-i", str(R / "assets" / "music" / "calm_01.wav")]
if VO.exists():
    ins += ["-i", str(VO)]
    fc += (f"[2:a]atrim=0:{CD},asetpts=PTS-STARTPTS,volume=0.12,afade=t=in:d=0.3,afade=t=out:st={CD-0.5}:d=0.5,aformat=sample_rates=44100:channel_layouts=stereo[m];"
           f"[3:a]adelay=200|200,apad=whole_dur={CD},aformat=sample_rates=44100:channel_layouts=stereo[vo];"
           f"[m][vo]amix=inputs=2:duration=first:normalize=0,atrim=0:{CD}[a1];")
else:
    fc += (f"[2:a]atrim=0:{CD},asetpts=PTS-STARTPTS,volume=0.25,afade=t=in:d=0.3,afade=t=out:st={CD-0.6}:d=0.6,aformat=sample_rates=44100:channel_layouts=stereo[a1];")
fc += "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
print(out, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip())
