from dataclasses import dataclass
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from moviepy.editor import ImageClip, VideoClip


@dataclass
class KenBurnsConfig:
	zoom_end: float = 1.1
	pan: str = "right"  # one of: left,right,up,down,center
	ease: str = "linear"  # future: ease in/out


@dataclass
class TextOverlayConfig:
	title: Optional[str] = None
	subtitle: Optional[str] = None
	font: Optional[str] = None
	title_size: int = 72
	subtitle_size: int = 42
	color: Tuple[int, int, int] = (255, 255, 255)
	shadow: bool = True
	shadow_color: Tuple[int, int, int] = (0, 0, 0)
	shadow_offset: Tuple[int, int] = (2, 2)
	position: str = "bottom"  # top, center, bottom
	margin: int = 60


def _load_font(path: Optional[str], size: int) -> ImageFont.FreeTypeFont:
	try:
		if path:
			return ImageFont.truetype(path, size)
		return ImageFont.load_default()
	except Exception:
		return ImageFont.load_default()


def compose_text_overlay(base: Image.Image, cfg: TextOverlayConfig) -> Image.Image:
	if not cfg.title and not cfg.subtitle:
		return base

	image = base.convert("RGBA")
	draw = ImageDraw.Draw(image)

	title_font = _load_font(cfg.font, cfg.title_size)
	sub_font = _load_font(cfg.font, cfg.subtitle_size)

	title_w, title_h = draw.textbbox((0, 0), cfg.title or "", font=title_font)[2:]
	sub_w, sub_h = draw.textbbox((0, 0), cfg.subtitle or "", font=sub_font)[2:]

	width, height = image.size
	block_h = title_h + (sub_h if cfg.subtitle else 0) + (cfg.margin // 2)
	if cfg.position == "top":
		y = cfg.margin
	elif cfg.position == "center":
		y = (height - block_h) // 2
	else:
		y = height - block_h - cfg.margin

	def draw_text(text: str, font: ImageFont.FreeTypeFont, y_pos: int):
		if not text:
			return y_pos
		w = draw.textbbox((0, 0), text, font=font)[2]
		x = (width - w) // 2
		if cfg.shadow:
			shadow_pos = (x + cfg.shadow_offset[0], y_pos + cfg.shadow_offset[1])
			draw.text(shadow_pos, text, font=font, fill=cfg.shadow_color)
		draw.text((x, y_pos), text, font=font, fill=cfg.color)
		return y_pos + font.size + (cfg.margin // 4)

	y_current = y
	y_current = draw_text(cfg.title or "", title_font, y_current)
	y_current = draw_text(cfg.subtitle or "", sub_font, y_current)

	return image


def ken_burns_clip(
	image_path: str,
	duration: float,
	size: Tuple[int, int],
	cfg: KenBurnsConfig,
	text: Optional[TextOverlayConfig] = None,
) -> VideoClip:
	# Load and letterbox/pad to target size maintaining aspect ratio
	base = Image.open(image_path).convert("RGB")
	w, h = base.size
	tw, th = size

	ratio = min(tw / w, th / h)
	new_w, new_h = int(w * ratio), int(h * ratio)
	resized = base.resize((new_w, new_h), Image.LANCZOS)
	canvas = Image.new("RGB", (tw, th), (0, 0, 0))
	offset = ((tw - new_w) // 2, (th - new_h) // 2)
	canvas.paste(resized, offset)

	if text and (text.title or text.subtitle):
		canvas = compose_text_overlay(canvas, text).convert("RGB")

	# prepare start and end crop boxes for pan + zoom
	zoom_end = max(cfg.zoom_end, 1.0)
	start_box = (0, 0, tw, th)
	end_w, end_h = int(tw / zoom_end), int(th / zoom_end)

	if cfg.pan == "left":
		end_x = 0
		end_y = (th - end_h) // 2
	elif cfg.pan == "right":
		end_x = tw - end_w
		end_y = (th - end_h) // 2
	elif cfg.pan == "up":
		end_x = (tw - end_w) // 2
		end_y = 0
	elif cfg.pan == "down":
		end_x = (tw - end_w) // 2
		end_y = th - end_h
	else:
		end_x = (tw - end_w) // 2
		end_y = (th - end_h) // 2

	end_box = (end_x, end_y, end_x + end_w, end_y + end_h)

	arr = np.array(canvas)

	def make_frame(t: float):
		progress = min(max(t / max(duration, 1e-6), 0.0), 1.0)
		x0 = int(start_box[0] + (end_box[0] - start_box[0]) * progress)
		y0 = int(start_box[1] + (end_box[1] - start_box[1]) * progress)
		x1 = int(start_box[2] + (end_box[2] - start_box[2]) * progress)
		y1 = int(start_box[3] + (end_box[3] - start_box[3]) * progress)
		frame = arr[y0:y1, x0:x1]
		frame_img = Image.fromarray(frame).resize((tw, th), Image.LANCZOS)
		return np.asarray(frame_img, dtype=np.uint8)

	clip = VideoClip(make_frame=make_frame, duration=duration)
	return clip
