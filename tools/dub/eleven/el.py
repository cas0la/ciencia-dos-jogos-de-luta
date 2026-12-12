import json, os, urllib.request, urllib.parse, pathlib
KEY = pathlib.Path(os.path.expanduser('~/.config/elevenlabs/key.txt')).read_text(encoding='utf-8-sig').strip()
BASE = 'https://api.elevenlabs.io'
def req(path, body=None, params=None, raw=False):
    url = BASE + path + ('?' + urllib.parse.urlencode(params) if params else '')
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=120) as f:
        b = f.read()
    return b if raw else json.loads(b)
def tts(voice_id, text, out, model='eleven_v3', settings=None, lang=None):
    body = {'text': text, 'model_id': model}
    if settings: body['voice_settings'] = settings
    if lang: body['language_code'] = lang
    pathlib.Path(out).write_bytes(req(f'/v1/text-to-speech/{voice_id}', body, {'output_format': 'mp3_44100_128'}, raw=True))
