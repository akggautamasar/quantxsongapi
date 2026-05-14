from flask import Flask, jsonify, request, Response
import yt_dlp
import json

app = Flask(__name__)

YDL_OPTS_BASE = {
    'quiet': True,
    'no_warnings': True,
    'extract_flat': False,
    'nocheckcertificate': True,
}

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'service': 'QuantX YouTube API'})

@app.route('/api/search')
def search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'Missing query parameter ?q='}), 400

    try:
        opts = {
            **YDL_OPTS_BASE,
            'extract_flat': True,
            'playlist_items': '1:5',
        }

        with yt_dlp.YoutubeDL(opts) as ydl:
            result = ydl.extract_info(f'ytsearch5:{query}', download=False)

        videos = []
        for entry in result.get('entries', []):
            if not entry:
                continue
            videos.append({
                'id': entry.get('id'),
                'title': entry.get('title'),
                'channel': entry.get('uploader') or entry.get('channel', 'Unknown'),
                'duration': entry.get('duration'),
                'duration_str': fmt_duration(entry.get('duration')),
                'thumbnail': f"https://img.youtube.com/vi/{entry.get('id')}/mqdefault.jpg",
                'url': f"https://www.youtube.com/watch?v={entry.get('id')}"
            })

        return jsonify({'results': videos})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/audio')
def audio():
    video_id = request.args.get('id', '').strip()
    if not video_id:
        return jsonify({'error': 'Missing ?id= parameter'}), 400

    url = f'https://www.youtube.com/watch?v={video_id}'

    try:
        opts = {
            **YDL_OPTS_BASE,
            'format': 'bestaudio[ext=m4a]/bestaudio/best',
        }

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        # Get direct audio URL
        audio_url = None
        fmt = info.get('requested_formats') or [info]
        for f in fmt:
            if f.get('url'):
                audio_url = f['url']
                break

        if not audio_url:
            return jsonify({'error': 'Could not extract audio URL'}), 500

        return jsonify({
            'id': info.get('id'),
            'title': info.get('title'),
            'channel': info.get('uploader') or info.get('channel', 'Unknown'),
            'duration': info.get('duration'),
            'duration_str': fmt_duration(info.get('duration')),
            'thumbnail': f"https://img.youtube.com/vi/{info.get('id')}/mqdefault.jpg",
            'audio_url': audio_url,
            'ext': info.get('ext', 'm4a'),
            'filesize': info.get('filesize') or info.get('filesize_approx')
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download')
def download():
    """Download audio and stream it directly to the caller (bot)."""
    video_id = request.args.get('id', '').strip()
    if not video_id:
        return jsonify({'error': 'Missing ?id= parameter'}), 400

    url = f'https://www.youtube.com/watch?v={video_id}'

    try:
        import tempfile, os, re

        opts = {
            **YDL_OPTS_BASE,
            'format': 'bestaudio[filesize<45M]/bestaudio[ext=m4a]/bestaudio/best',
            'outtmpl': os.path.join(tempfile.gettempdir(), '%(id)s.%(ext)s'),
        }

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)

        ext = info.get('ext', 'm4a')
        filepath = os.path.join(tempfile.gettempdir(), f"{info['id']}.{ext}")

        if not os.path.exists(filepath):
            return jsonify({'error': 'Download failed'}), 500

        title = info.get('title', 'audio')
        safe_title = re.sub(r'[^a-zA-Z0-9 _\-]', '', title).strip() or 'audio'
        filename = f"{safe_title}.{ext}"

        def generate():
            with open(filepath, 'rb') as f:
                while chunk := f.read(8192):
                    yield chunk
            os.remove(filepath)

        return Response(
            generate(),
            mimetype='audio/mp4',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'X-Title': title,
                'X-Channel': info.get('uploader') or info.get('channel', 'Unknown'),
                'X-Duration': str(int(info.get('duration') or 0)),
                'X-Filename': filename,
            }
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500


def fmt_duration(seconds):
    if not seconds:
        return '?'
    seconds = int(seconds)
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h:
        return f'{h}:{m:02}:{s:02}'
    return f'{m}:{s:02}'


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
