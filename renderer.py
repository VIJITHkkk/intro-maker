"""Plan (JSON) -> intro video, using ffmpeg + Pillow."""
import os, subprocess, tempfile, shutil
from PIL import Image, ImageDraw, ImageFont

FPS = 30
_FONTS = [os.environ.get("FONT_PATH", ""),
          "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
          "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
          "C:/Windows/Fonts/arialbd.ttf"]
FONT = next((f for f in _FONTS if f and os.path.exists(f)), None)
if not FONT:
    raise RuntimeError("No bold font found. Set FONT_PATH to a .ttf file.")

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])

def rgb(h, a=255):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (a,)

def make_ribbon(text, path, color, accent, S):
    f = ImageFont.truetype(FONT, 46); rw, rh = 900, 96
    im = Image.new("RGBA", (rw + 80, rh + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dark = tuple(int(c * .7) for c in rgb(color)[:3]) + (255,)
    d.rounded_rectangle((44, 18, 44 + rw, 18 + rh), 14, fill=(0, 0, 0, 110))
    d.rounded_rectangle((40, 10, 40 + rw, 10 + rh), 14, fill=rgb(color), outline=rgb(accent), width=4)
    d.polygon([(0, 30), (46, 30), (46, 10 + rh), (0, 10 + rh), (24, 20 + rh // 2)], fill=dark)
    d.polygon([(rw + 80, 30), (rw + 34, 30), (rw + 34, 10 + rh), (rw + 80, 10 + rh), (rw + 56, 20 + rh // 2)], fill=dark)
    while d.textlength(text, font=f) > rw - 60 and f.size > 20:
        f = ImageFont.truetype(FONT, f.size - 2)
    tw = d.textlength(text, font=f)
    d.text(((rw + 80 - tw) / 2, 10 + (rh - f.size) / 2 - 6), text, font=f, fill=rgb(accent))
    im.save(path)

def make_tag(text, path, color):
    f = ImageFont.truetype(FONT, 40)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw = int(d0.textlength(text, font=f))
    im = Image.new("RGBA", (tw + 20, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((12, 12), text, font=f, fill=(0, 0, 0, 150)); d.text((10, 8), text, font=f, fill=rgb(color))
    im.save(path)

def make_spark(path, color):
    im = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(30,0),(36,24),(60,30),(36,36),(30,60),(24,36),(0,30),(24,24)], fill=rgb(color))
    im.save(path)

def text_clip(i, sc, S, tmp):
    D = float(sc["duration"]); out = os.path.join(tmp, f"s{i}.mp4")
    tf = os.path.join(tmp, f"t{i}.txt"); open(tf, "w", encoding="utf-8").write(sc["text"])
    longest = max(len(l) for l in sc["text"].split("\n"))
    fs = int(max(36, min(150, S * .88 / max(1, longest * .62))))
    vf = (f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize={fs}:fontcolor={sc.get('fg','#ffffff')}:"
          f"line_spacing=12:x=(w-text_w)/2:y=(h-text_h)/2+if(lt(t\\,0.35)\\,(0.35-t)*90\\,0):"
          f"alpha='min(t/0.3\\,1)*min(({D}-t)/0.25\\,1)',format=yuv420p")
    run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"color=c={sc.get('bg','#111111')}:s={S}x{S}:d={D}:r={FPS}",
         "-vf",vf,"-c:v","libx264","-crf","18","-pix_fmt","yuv420p",out])
    return out

def logo_clip(sc, S, tmp, logo):
    D = float(sc["duration"]); out = os.path.join(tmp, "logo.mp4")
    ribbon, tag, spark = (os.path.join(tmp, n) for n in ("ribbon.png", "tag.png", "spark.png"))
    acc = sc.get("accent", "#FFD678"); make_spark(spark, acc)
    make_ribbon(sc.get("ribbon_text", ""), ribbon, sc.get("ribbon_color", "#C41E3A"), acc, S)
    make_tag(sc.get("tagline", ""), tag, sc.get("tagline_color", "#FFF4D6"))
    L = int(S * .58); k = S / 1080
    sp = [(.16,.2,.9),(.82,.28,1.0),(.2,.64,1.1),(.8,.58,1.2),(.5,.12,1.3)]
    fc = (f"[1:v]format=rgba,scale=w='{L}*(0.55+0.45*(1-pow(1-min(t/0.7\\,1)\\,3)))':h=-2:eval=frame[lg];"
          f"[0:v][lg]overlay=x='(W-w)/2':y='(H-h)/2-0.07*H'[v1];"
          f"[2:v]format=rgba,scale={int(S*.8)}:-1[rib];[3:v]format=rgba,fade=in:st=1.7:d=0.5:alpha=1[tg];"
          f"[4:v]format=rgba,scale={int(44*k)}:-1,split=5[a][b][c][d][e];"
          f"[v1][rib]overlay=x=(W-w)/2:y='if(lt(t\\,1),H+10,if(lt(t\\,1.5),H+10-(1-pow(1-(t-1)/0.5\\,3))*(H+10-0.83*H),0.83*H))'[v2];"
          f"[v2][tg]overlay=x=(W-w)/2:y={int(S*.02)}:enable='gte(t,1.7)'[v3];")
    prev = "v3"
    for n, ((x, y, t0), lab) in enumerate(zip(sp, "abcde")):
        nxt = f"v{4+n}"
        fc += f"[{prev}][{lab}]overlay=x={int(S*x)}:y={int(S*y)}:enable='between(t,{1.4+t0*.3+n*.25},{1.9+t0*.3+n*.25})'[{nxt}];"; prev = nxt
    fc += f"[{prev}]fade=t=out:st={D-.4}:d=0.4,format=yuv420p[vo]"
    run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"color=c={sc.get('bg','#0A8FB4')}:s={S}x{S}:d={D}:r={FPS}",
         "-loop","1","-framerate",str(FPS),"-t",str(D),"-i",logo,
         "-loop","1","-framerate",str(FPS),"-t",str(D),"-i",ribbon,
         "-loop","1","-framerate",str(FPS),"-t",str(D),"-i",tag,
         "-loop","1","-framerate",str(FPS),"-t",str(D),"-i",spark,
         "-filter_complex",fc,"-map","[vo]","-t",str(D),"-c:v","libx264","-crf","17","-pix_fmt","yuv420p",out])
    return out

def sfx(total, hits, chimes, out):
    """Simple whooshes (noise sweeps) + chimes, all synthesized."""
    ins, parts, labels = [], [], []
    for n, t in enumerate(hits):
        ins += ["-f","lavfi","-i","anoisesrc=d=1:c=pink:a=0.5"]
        parts.append(f"[{n}:a]highpass=f=300,lowpass=f=3500,afade=t=in:d=0.4,afade=t=out:st=0.4:d=0.6,volume=0.5,adelay={int(t*1000)}|{int(t*1000)}[w{n}]"); labels.append(f"[w{n}]")
    base = len(hits)
    for m, t in enumerate(chimes):
        for j, fq in enumerate((1760, 2349)):
            i = base + m * 2 + j
            ins += ["-f","lavfi","-i",f"sine=f={fq}:d=1.2"]
            parts.append(f"[{i}:a]afade=t=out:d=1.1,volume={0.12 if j==0 else 0.09},adelay={int(t*1000)}|{int(t*1000)}[c{i}]"); labels.append(f"[c{i}]")
    if not labels:
        run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"anullsrc=r=44100:cl=stereo","-t",str(total),out]); return
    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,apad=whole_dur={total},atrim=0:{total},afade=t=out:st={total-.5}:d=0.5[o]"
    run(["ffmpeg","-y","-v","error",*ins,"-filter_complex",fc,"-map","[o]","-ar","44100",out])

def render(plan, logo_path, out_path):
    S = int(plan.get("size", 1080)); tmp = tempfile.mkdtemp()
    try:
        scenes = plan["scenes"]; clips, t, hits, chimes = [], 0.0, [], []
        for i, sc in enumerate(scenes):
            sc["duration"] = max(0.8, min(float(sc["duration"]), 6))
            if sc["type"] == "logo":
                clips.append(logo_clip(sc, S, tmp, logo_path)); hits += [t + 1.0 - .3]; chimes += [t + 1.7]
            else:
                clips.append(text_clip(i, sc, S, tmp))
                if i: hits.append(t - .1)
            t += sc["duration"]
        lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
        vid = os.path.join(tmp, "v.mp4"); run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-c","copy",vid])
        aud = os.path.join(tmp, "a.wav"); sfx(t, hits, chimes, aud)
        run(["ffmpeg","-y","-v","error","-i",vid,"-i",aud,"-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",out_path])
        return t
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
