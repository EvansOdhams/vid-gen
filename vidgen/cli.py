import os
import sys
import argparse
from typing import Tuple, List, Optional
import yaml
from rich import print

from .effects import KenBurnsConfig, TextOverlayConfig
from .render import VideoRenderConfig, build_slideshow


def parse_size(s: str) -> Tuple[int, int]:
	try:
		w, h = s.lower().split("x")
		return int(w), int(h)
	except Exception:
		raise argparse.ArgumentTypeError("Size must be WIDTHxHEIGHT, e.g., 1920x1080")


def load_config(path: str):
	with open(path, "r", encoding="utf-8") as f:
		return yaml.safe_load(f)


def build_from_args(args):
	if args.config:
		cfg_yaml = load_config(args.config)
		input_folder = cfg_yaml.get("input")
		output_path = cfg_yaml.get("output")
		fps = int(cfg_yaml.get("fps", 30))
		size = parse_size(str(cfg_yaml.get("size", "1920x1080")))
		slide_duration = float(cfg_yaml.get("slide_duration", 6))
		transition = cfg_yaml.get("transition", "crossfade")
		music_path = cfg_yaml.get("music")
		music_volume = float(cfg_yaml.get("music_volume", 0.6))
		fade_in = float(cfg_yaml.get("fade_in", 0.5))
		fade_out = float(cfg_yaml.get("fade_out", 1.0))

		video_cfg = VideoRenderConfig(
			fps=fps,
			size=size,
			slide_duration=slide_duration,
			transition=transition,
			music_path=music_path,
			music_volume=music_volume,
			music_fade_in=fade_in,
			music_fade_out=fade_out,
		)

		per_slide_text: Optional[List[TextOverlayConfig]] = None
		per_slide_kb: Optional[List[KenBurnsConfig]] = None
		slides = cfg_yaml.get("slides") or []
		if slides:
			per_slide_text = []
			per_slide_kb = []
			for s in slides:
				text = TextOverlayConfig(
					title=s.get("title"),
					subtitle=s.get("subtitle"),
					font=s.get("font"),
				)
				kb = KenBurnsConfig(
					zoom_end=float(s.get("zoom", 1.1)),
					pan=str(s.get("pan", "right")),
				)
				per_slide_text.append(text)
				per_slide_kb.append(kb)

		build_slideshow(input_folder, output_path, video_cfg, per_slide_text, per_slide_kb)
		return

	# direct args mode
	input_folder = args.input
	output_path = args.output
	video_cfg = VideoRenderConfig(
		fps=args.fps,
		size=args.size,
		slide_duration=args.duration,
		transition=args.transition,
		music_path=args.music,
	)

	# simple one-shot overlay if provided
	per_slide_text = None
	if args.title or args.subtitle:
		text_overlay = TextOverlayConfig(title=args.title, subtitle=args.subtitle)
		per_slide_text = [text_overlay]

	build_slideshow(input_folder, output_path, video_cfg, per_slide_text)


def main(argv=None):
	parser = argparse.ArgumentParser(description="Create motion-graphics videos from images")
	parser.add_argument("--input", type=str, help="Input images folder")
	parser.add_argument("--output", type=str, help="Output video path")
	parser.add_argument("--fps", type=int, default=30)
	parser.add_argument("--duration", type=float, default=6.0, help="Slide duration seconds")
	parser.add_argument("--size", type=parse_size, default="1920x1080")
	parser.add_argument("--transition", type=str, choices=["crossfade", "cut"], default="crossfade")
	parser.add_argument("--music", type=str, default=None, help="Background music file")
	parser.add_argument("--title", type=str, default=None)
	parser.add_argument("--subtitle", type=str, default=None)
	parser.add_argument("--config", type=str, default=None, help="YAML config file")

	args = parser.parse_args(argv)
	build_from_args(args)


if __name__ == "__main__":
	main()
