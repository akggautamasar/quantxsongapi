# QuantX YouTube API

A simple Flask API wrapping yt-dlp for YouTube search and audio extraction.

## Endpoints

- `GET /` — Health check
- `GET /api/search?q=song+name` — Search YouTube (returns 5 results)
- `GET /api/audio?id=VIDEO_ID` — Get audio URL for a video

## Deploy on Render

1. Push this folder to a new GitHub repo
2. Go to render.com → New → Web Service
3. Connect the GitHub repo
4. Settings:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --timeout 120 --workers 1`
5. Click Deploy

Your API will be live at `https://quantx-yt-api.onrender.com`

## Test it

```
https://your-app.onrender.com/api/search?q=shape+of+you
https://your-app.onrender.com/api/audio?id=JGwWNGJdvx8
```
