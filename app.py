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
