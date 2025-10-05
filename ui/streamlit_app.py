import os
import tempfile
import streamlit as st
from typing import List
import sys

# Ensure local package is importable when running via Streamlit
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
	sys.path.insert(0, PROJECT_ROOT)

from vidgen.render import VideoRenderConfig, build_slideshow
from vidgen.effects import TextOverlayConfig, KenBurnsConfig


st.set_page_config(page_title="Image → Video Generator", page_icon="🎬", layout="wide")

st.title("🎬 Image → Motion Video Generator")
st.write("Upload images or point to a folder, then generate a video with Ken Burns effects, transitions, overlays, and optional music.")

with st.sidebar:
	st.header("Settings")
	fps = st.number_input("FPS", min_value=10, max_value=60, value=30)
	width = st.number_input("Width", min_value=320, max_value=3840, value=1920)
	height = st.number_input("Height", min_value=240, max_value=2160, value=1080)
	slide_duration = st.number_input("Slide Duration (s)", min_value=1.0, max_value=30.0, value=6.0, step=0.5)
	transition = st.selectbox("Transition", ["crossfade", "cut"], index=0)
	crossfade = st.number_input("Crossfade Duration (s)", min_value=0.0, max_value=3.0, value=0.75, step=0.05)
	music_file = st.file_uploader("Background Music (mp3/wav)", type=["mp3", "wav"], accept_multiple_files=False)
	music_volume = st.slider("Music Volume", 0.0, 1.0, 0.6, 0.05)
	fade_in = st.number_input("Music Fade In (s)", min_value=0.0, max_value=5.0, value=0.5, step=0.1)
	fade_out = st.number_input("Music Fade Out (s)", min_value=0.0, max_value=5.0, value=1.0, step=0.1)

	st.markdown("---")
	title = st.text_input("Title (optional)")
	subtitle = st.text_input("Subtitle (optional)")
	kb_zoom = st.slider("Zoom End", 1.0, 1.5, 1.1, 0.01)
	kb_pan = st.selectbox("Pan Direction", ["right", "left", "up", "down", "center"], index=0)

st.subheader("Input Images")
col_upload, col_folder = st.columns(2)

uploaded_files = []
input_folder = ""

with col_upload:
	uploaded_files = st.file_uploader("Upload images", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
	st.caption("You can upload multiple images; they will be sorted by filename.")

with col_folder:
	input_folder = st.text_input("Or enter an existing images folder path")

# Prepare a working directory with images
work_dir = tempfile.mkdtemp(prefix="vidgen_")
images_dir = os.path.join(work_dir, "images")
os.makedirs(images_dir, exist_ok=True)

saved_paths: List[str] = []

if uploaded_files:
	for f in uploaded_files:
		dest = os.path.join(images_dir, f.name)
		with open(dest, "wb") as out:
			out.write(f.read())
	saved_paths = [os.path.join(images_dir, name) for name in sorted(os.listdir(images_dir))]
elif input_folder:
	if os.path.isdir(input_folder):
		for name in sorted(os.listdir(input_folder)):
			ext = os.path.splitext(name)[1].lower()
			if ext in {".jpg", ".jpeg", ".png", ".webp"}:
				saved_paths.append(os.path.join(input_folder, name))
	else:
		st.error(f"Folder not found: {input_folder}")

if saved_paths:
	st.success(f"Loaded {len(saved_paths)} images")
	st.image(saved_paths[:6], caption=[os.path.basename(p) for p in saved_paths[:6]], width=256)

out_col1, out_col2 = st.columns([1, 2])

with out_col1:
	generate = st.button("Generate Video", type="primary", use_container_width=True)

with out_col2:
	output_name = st.text_input("Output filename", value="video.mp4")
	output_dir = st.text_input("Output folder", value=os.path.join(work_dir, "out"))

if generate:
	if not saved_paths:
		st.warning("Please upload images or specify a valid folder.")
		st.stop()

	os.makedirs(output_dir, exist_ok=True)
	output_path = os.path.join(output_dir, output_name)

	video_cfg = VideoRenderConfig(
		fps=int(fps),
		size=(int(width), int(height)),
		slide_duration=float(slide_duration),
		transition=transition,
		crossfade_duration=float(crossfade),
	)

	# Optional music: save to temp file if uploaded
	music_path = None
	if music_file is not None:
		music_path = os.path.join(work_dir, music_file.name)
		with open(music_path, "wb") as m:
			m.write(music_file.read())
		video_cfg.music_path = music_path
		video_cfg.music_volume = float(music_volume)
		video_cfg.music_fade_in = float(fade_in)
		video_cfg.music_fade_out = float(fade_out)

	# Overlay and Ken Burns defaults for all slides
	per_slide_text = None
	if title or subtitle:
		per_slide_text = [TextOverlayConfig(title=title or None, subtitle=subtitle or None)]

	per_slide_kb = [KenBurnsConfig(zoom_end=float(kb_zoom), pan=kb_pan)]

	# Build using a temp folder that contains the selected images
	# The library consumes a folder path; replicate saved_paths into images_dir already present
	try:
		build_slideshow(images_dir, output_path, video_cfg, per_slide_text, per_slide_kb)
		st.success("Video generated!")
		st.video(output_path)
		st.write(f"Saved to: {output_path}")
	except Exception as e:
		st.error(f"Failed to generate video: {e}")
