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
        print("Success! Redirecting to audio stream...")
        # Redirect directly to the raw audio stream!
        return redirect(audio_url)
    else:
        return jsonify({'error': 'Could not extract audio stream'}), 500

if __name__ == '__main__':
    # Run on all interfaces so the Android Emulator (10.0.2.2) can access it
    app.run(host='0.0.0.0', port=5000, debug=True)
