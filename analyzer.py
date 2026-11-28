"""Reference video -> edit plan (JSON) using Claude vision."""
import os, json, base64, glob, subprocess, tempfile, re

PROMPT = """You are a motion-graphics editor. These are evenly spaced frames (in order) from a reference intro video of {dur:.1f}s.
Study its structure: how many scenes, colours, text, pacing. Then write an edit plan that recreates the same STYLE and PACING
for a new channel, in {target} seconds total (between 9 and 11). Use only these scene types:
- {{"type":"text","text":"...","bg":"#hex","fg":"#hex","duration":seconds}}  (short punchy text card, max 3 lines)
- {{"type":"logo","bg":"#hex","accent":"#hex","ribbon_color":"#hex","ribbon_text":"...","tagline":"...","tagline_color":"#hex","duration":seconds}}  (ALWAYS the last scene)
Channel name: {name}. Ribbon text: {ribbon}. Tagline: {tagline}.
Reply with ONLY JSON: {{"size":1080,"scenes":[...]}}"""

def frames(path, n=8):
    tmp = tempfile.mkdtemp()
    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path]))
    subprocess.run(["ffmpeg","-y","-v","error","-i",path,"-vf",f"fps={n/dur},scale=512:-2","-frames:v",str(n),f"{tmp}/f%02d.jpg"],check=True)
    return dur, sorted(glob.glob(f"{tmp}/*.jpg"))

def analyze(video_path, name, ribbon, tagline, target=10.0):
    import anthropic
    dur, fs = frames(video_path)
    content = [{"type":"image","source":{"type":"base64","media_type":"image/jpeg",
                "data":base64.b64encode(open(f,"rb").read()).decode()}} for f in fs]
    content.append({"type":"text","text":PROMPT.format(dur=dur,target=target,name=name,ribbon=ribbon,tagline=tagline)})
    msg = anthropic.Anthropic().messages.create(model=os.environ.get("CLAUDE_MODEL","claude-sonnet-5-5"),
                                                max_tokens=1500, messages=[{"role":"user","content":content}])
    txt = "".join(b.text for b in msg.content if b.type == "text")
    plan = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
    assert plan["scenes"][-1]["type"] == "logo", "last scene must be logo"
    return plan

def default_plan(name, ribbon, tagline):
    return {"size":1080,"scenes":[
        {"type":"text","text":"READY?","bg":"#FAFAFA","fg":"#111111","duration":1.6},
        {"type":"text","text":name.upper(),"bg":"#C41E3A","fg":"#FFFFFF","duration":2.0},
        {"type":"logo","bg":"#0A8FB4","accent":"#FFD678","ribbon_color":"#C41E3A","ribbon_text":ribbon,
         "tagline":tagline,"tagline_color":"#FFF4D6","duration":6.0}]}
