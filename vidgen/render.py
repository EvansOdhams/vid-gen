from dataclasses import dataclass
from typing import List, Optional, Tuple
import os
from moviepy.editor import concatenate_videoclips, AudioFileClip
from moviepy.editor import CompositeAudioClip
from .effects import ken_burns_clip, KenBurnsConfig, TextOverlayConfig


@dataclass
class VideoRenderConfig:
	fps: int = 30
	size: Tuple[int, int] = (1920, 1080)
	slide_duration: float = 6.0
	transition: str = "crossfade"  # crossfade or cut
	crossfade_duration: float = 0.75
	music_path: Optional[str] = None
	music_volume: float = 0.6
	music_fade_in: float = 0.5
	music_fade_out: float = 1.0


def _list_images(folder: str) -> List[str]:
	if not os.path.isdir(folder):
		raise FileNotFoundError(f"Input folder not found: {folder}")
	valid_ext = {".jpg", ".jpeg", ".png", ".webp"}
	files = [
		os.path.join(folder, f)
		for f in sorted(os.listdir(folder))
		if os.path.splitext(f)[1].lower() in valid_ext
	]
	return files


def build_slideshow(
	input_folder: str,
	output_path: str,
	cfg: VideoRenderConfig,
	per_slide_text: Optional[List[TextOverlayConfig]] = None,
	per_slide_kb: Optional[List[KenBurnsConfig]] = None,
) -> None:
	image_paths = _list_images(input_folder)
	if not image_paths:
		raise ValueError("No images found in input folder")

	# Normalize single overlay/KB configs to all slides
	if per_slide_text and len(per_slide_text) == 1:
		per_slide_text = per_slide_text * len(image_paths)
	if per_slide_kb and len(per_slide_kb) == 1:
		per_slide_kb = per_slide_kb * len(image_paths)

	clips = []
	for idx, img in enumerate(image_paths):
		kb = per_slide_kb[idx] if per_slide_kb and idx < len(per_slide_kb) else KenBurnsConfig()
		text = per_slide_text[idx] if per_slide_text and idx < len(per_slide_text) else None
		clip = ken_burns_clip(
			image_path=img,
			duration=cfg.slide_duration,
			size=cfg.size,
			cfg=kb,
			text=text,
		)
		clips.append(clip)

	if cfg.transition == "crossfade" and len(clips) > 1:
		final = concatenate_videoclips(clips, method="compose", padding=-cfg.crossfade_duration)
		final = final.crossfadein(cfg.crossfade_duration)
	else:
		final = concatenate_videoclips(clips, method="compose")

	if cfg.music_path and os.path.exists(cfg.music_path):
		music = AudioFileClip(cfg.music_path).volumex(cfg.music_volume)
		music = music.audio_fadein(cfg.music_fade_in).audio_fadeout(cfg.music_fade_out)
		music = music.set_duration(final.duration)
		final = final.set_audio(CompositeAudioClip([music]))

	# Ensure output directory exists
	out_dir = os.path.dirname(os.path.abspath(output_path))
	if out_dir:
		os.makedirs(out_dir, exist_ok=True)

	final.write_videofile(
		output_path,
		fps=cfg.fps,
		audio=bool(cfg.music_path),
		codec="libx264",
		preset="medium",
		threads=4,
	)
