# Intro Maker

Reference video -> Claude studies the style -> edit plan (JSON) -> ffmpeg renders your intro.

## Run
1. Install ffmpeg (ffmpeg -version must work) and Python 3.10+
2. pip install -r requirements.txt
3. export ANTHROPIC_API_KEY=your_key      (Windows: set ANTHROPIC_API_KEY=your_key)
   optional: export FONT_PATH=/path/to/bold-font.ttf
4. python app.py  -> open http://localhost:5000 (phone on same wifi: http://<pc-ip>:5000)

Without an API key the app still works using a default plan you can edit.
Scene types: "text" (text card) and "logo" (logo + ribbon + tagline + sparkles, always last).

## Deploy (Render / Railway / Fly.io)
1. Push this folder to a GitHub repo (the API key is NOT in the code; .env is git-ignored).
2. Create a new Web Service from the repo; choose "Docker" (the Dockerfile is detected).
3. Add environment variable ANTHROPIC_API_KEY in the host's dashboard.
4. Deploy, then open the public URL.
Note: free tiers sleep when idle and rendering uses CPU, so the first video may be slow.
