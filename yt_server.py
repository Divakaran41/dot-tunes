from flask import Flask, request, jsonify, redirect
import yt_dlp
import os

app = Flask(__name__)

def get_best_audio_url(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # Configure yt-dlp to extract the best audio format
    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'youtube_include_dash_manifest': False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if 'url' in info:
                return info['url']
            
            # If primary url is not available, look for requested_formats
            if 'requested_formats' in info:
                for f in info['requested_formats']:
                    if 'acodec' in f and f['acodec'] != 'none':
                        return f['url']
                        
            # Iterate all formats
            if 'formats' in info:
                audio_formats = [f for f in info['formats'] if f.get('acodec') != 'none' and f.get('vcodec') == 'none']
                if audio_formats:
                    # Sort by audio bitrate
                    audio_formats.sort(key=lambda x: x.get('abr') or 0, reverse=True)
                    return audio_formats[0]['url']
                    
            return None
    except Exception as e:
        print(f"Error extracting audio: {e}")
        return None

@app.route('/')
def home():
    return "YouTube Audio Proxy is running!"

@app.route('/stream', methods=['GET'])
def stream():
    video_id = request.args.get('id')
    if not video_id:
        return jsonify({'error': 'No video id provided'}), 400
        
    print(f"Fetching audio for: {video_id}")
    audio_url = get_best_audio_url(video_id)
    
    if audio_url:
        print("Success! Proxying audio stream...")
        import requests
        from flask import Response
        
        try:
            # Proxy the stream directly to bypass IP mismatch 403 errors
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': '*/*',
            }
            # Add range header if the client requested it (for seeking support)
            range_header = request.headers.get('Range')
            if range_header:
                headers['Range'] = range_header
                
            req = requests.get(audio_url, headers=headers, stream=True)
            
            # Forward headers back to client
            resp_headers = {
                'Content-Type': req.headers.get('Content-Type', 'audio/webm'),
                'Accept-Ranges': 'bytes'
            }
            if 'Content-Length' in req.headers:
                resp_headers['Content-Length'] = req.headers['Content-Length']
            if 'Content-Range' in req.headers:
                resp_headers['Content-Range'] = req.headers['Content-Range']
                
            def generate():
                for chunk in req.iter_content(chunk_size=8192):
                    if chunk:
                        yield chunk
            
            return Response(generate(), status=req.status_code, headers=resp_headers)
        except Exception as e:
            print(f"Error proxying stream: {e}")
            return jsonify({'error': 'Error proxying stream'}), 500
    else:
        return jsonify({'error': 'Could not extract audio stream'}), 500

if __name__ == '__main__':
    # Run on all interfaces so the Android Emulator (10.0.2.2) can access it
    app.run(host='0.0.0.0', port=5000, debug=True)
