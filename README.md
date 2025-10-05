# Image Motion Video Generator

Create motion-graphics videos for YouTube from folders of still images using Ken Burns pan/zoom, smooth crossfades, text overlays, and optional background music. Built on MoviePy; no ImageMagick required.

## Features
- Ken Burns pan/zoom on each image
- Crossfade or hard cut transitions
- Title/subtitle overlays rendered with Pillow
- Background music with optional fade in/out
- Folder-based workflow and YAML config per project
- Simple CLI and Streamlit UI

## Quickstart

1) Install dependencies (Windows PowerShell):
```bash
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

2) Generate a video from a folder of images (CLI):
```bash
python -m vidgen.cli --input ./assets/images --output ./out/video.mp4 --fps 30 --duration 6 --size 1920x1080 --transition crossfade --music ./assets/music/bg.mp3 --title "My Video" --subtitle "Made with vidgen"
```

3) Or use a YAML config (CLI):
```bash
python -m vidgen.cli --config project.yml
```

4) Launch the UI (Streamlit):
```bash
streamlit run ui/streamlit_app.py
```
Then upload images or enter a folder path, tweak options, and click Generate.

Example `project.yml`:
```yaml
input: ./assets/images
output: ./out/video.mp4
fps: 30
size: 1920x1080
slide_duration: 6
transition: crossfade
music: ./assets/music/bg.mp3
music_volume: 0.6
fade_in: 0.5
fade_out: 1.0
slides:
  - file: hero.jpg
    title: "Welcome"
    subtitle: "Episode 1"
    pan: right
    zoom: 1.15
  - file: detail.png
    pan: up
    zoom: 1.1
```

## Notes
- Ensure `ffmpeg` is available on PATH. MoviePy will try to use `imageio-ffmpeg`.
- Supported images: jpg, jpeg, png, webp.
- Fonts: uses default system font if none provided.

## License
MIT
