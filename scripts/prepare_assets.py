"""Prepare hero PNGs, transparent sticker PNGs + manifest, and theme WebP wallpapers."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Iterable

from PIL import Image

HERO_SIZE = (1920, 1080)
STICKER_MAX_DIM = 256
STICKER_PAD = 4
WEBP_QUALITY = 88
MAX_WEBP_BYTES = 4 * 1024 * 1024  # 4 MiB strict limit

LIGHT_BG_RGB = (248, 247, 252)  # #F8F7FC
DARK_BG_RGB = (13, 16, 33)      # #0D1021

STICKER_SPECS: tuple[tuple[str, str], ...] = (
    ("coding", "加班写码"),
    ("debug", "抓虫Debug"),
    ("idea", "有点子"),
    ("cheer", "加油"),
    ("done", "搞定"),
    ("keyboard", "狂拍键盘"),
    ("firefight", "救火"),
    ("rate_limit", "限额429"),
    ("heart", "比心"),
    ("starry", "星星眼求求"),
    ("twins_work", "双子，加班与打盹"),
    ("twins_happy", "双子-迷思与开心"),
)


def _is_flat_white(rgb_a: tuple[int, int, int, int]) -> bool:
    r, g, b, a = rgb_a
    if a == 0:
        return False
    return r >= 242 and g >= 242 and b >= 242 and (max(r, g, b) - min(r, g, b)) <= 18


def _flood_fill_exterior_white(im: Image.Image) -> Image.Image:
    """Remove border-connected flat white background without touching interior highlights."""
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    # First denoise near-zero WebP alpha specks while keeping smooth AA edges
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a <= 8:
                px[x, y] = (0, 0, 0, 0)
            elif a >= 248:
                px[x, y] = (r, g, b, 255)

    # Seed BFS only from opaque near-white pixels touching the outer boundary
    visited = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()

    def try_seed(sx: int, sy: int) -> None:
        idx = sy * w + sx
        if visited[idx]:
            return
        if _is_flat_white(px[sx, sy]):
            visited[idx] = 1
            queue.append((sx, sy))

    for x in range(w):
        try_seed(x, 0)
        try_seed(x, h - 1)
    for y in range(h):
        try_seed(0, y)
        try_seed(w - 1, y)

    while queue:
        cx, cy = queue.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx] and _is_flat_white(px[nx, ny]):
                    visited[nidx] = 1
                    queue.append((nx, ny))

    return rgba


def process_sticker(src_path: Path, dst_path: Path) -> tuple[int, int]:
    with Image.open(src_path) as raw:
        cleaned = _flood_fill_exterior_white(raw)

    bbox = cleaned.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError(f"Sticker {src_path} became completely empty after background cleanup")

    cropped = cleaned.crop(bbox)
    max_inner = STICKER_MAX_DIM - (STICKER_PAD * 2)
    scale = min(max_inner / cropped.width, max_inner / cropped.height, 1.0)
    target_w = max(1, int(round(cropped.width * scale)))
    target_h = max(1, int(round(cropped.height * scale)))
    resized = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)

    canvas_w = target_w + (STICKER_PAD * 2)
    canvas_h = target_h + (STICKER_PAD * 2)
    out = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    out.paste(resized, (STICKER_PAD, STICKER_PAD), resized)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst_path, format="PNG", optimize=True)
    return out.size


def process_hero(src_path: Path, dst_path: Path) -> Image.Image:
    with Image.open(src_path) as raw:
        rgb = raw.convert("RGB")
    hero = rgb.resize(HERO_SIZE, Image.Resampling.LANCZOS)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    hero.save(dst_path, format="PNG", optimize=True)
    return hero


def blend_bottom_edge(hero: Image.Image, fade_rgb: tuple[int, int, int], fade_ratio: float = 0.20) -> Image.Image:
    """Smoothly blend the bottom portion of a 1920x1080 hero image into fade_rgb."""
    w, h = hero.size
    fade_start = int(round(h * (1.0 - fade_ratio)))
    fade_span = max(1, h - 1 - fade_start)

    # Build a 1xH mask column and resize horizontally for fast compositing
    mask_col = Image.new("L", (1, h), 0)
    mpx = mask_col.load()
    for y in range(fade_start, h):
        t = (y - fade_start) / fade_span
        smooth = t * t * (3.0 - 2.0 * t)
        mpx[0, y] = int(round(255.0 * smooth))

    mask = mask_col.resize((w, h), Image.Resampling.NEAREST)
    bg_layer = Image.new("RGB", (w, h), fade_rgb)
    return Image.composite(bg_layer, hero.convert("RGB"), mask)


def save_theme_webp(image: Image.Image, dst_path: Path) -> int:
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(dst_path, format="WEBP", quality=WEBP_QUALITY, method=6)
    return dst_path.stat().st_size


def verify_outputs(
    hero_paths: Iterable[Path],
    sticker_paths: Iterable[Path],
    manifest_path: Path,
    webp_paths: Iterable[Path],
) -> None:
    for hp in hero_paths:
        if not hp.is_file():
            raise FileNotFoundError(f"Missing hero PNG: {hp}")
        with Image.open(hp) as im:
            if im.size != HERO_SIZE:
                raise ValueError(f"Hero {hp} has size {im.size}, expected {HERO_SIZE}")

    for sp in sticker_paths:
        if not sp.is_file():
            raise FileNotFoundError(f"Missing sticker PNG: {sp}")
        with Image.open(sp) as im:
            if im.mode != "RGBA":
                raise ValueError(f"Sticker {sp} mode is {im.mode}, expected RGBA")
            w, h = im.size
            if w > STICKER_MAX_DIM or h > STICKER_MAX_DIM:
                raise ValueError(f"Sticker {sp} size {(w, h)} exceeds {STICKER_MAX_DIM}x{STICKER_MAX_DIM}")
            corners = ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))
            for cx, cy in corners:
                if im.getpixel((cx, cy))[3] != 0:
                    raise ValueError(f"Sticker {sp} corner {(cx, cy)} is not transparent")

    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing sticker manifest: {manifest_path}")
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest_data.get("stickers")
    if not isinstance(entries, list) or len(entries) != len(STICKER_SPECS):
        raise ValueError(f"Manifest {manifest_path} has invalid sticker count")

    for wp in webp_paths:
        if not wp.is_file():
            raise FileNotFoundError(f"Missing theme WebP: {wp}")
        size_bytes = wp.stat().st_size
        if size_bytes > MAX_WEBP_BYTES:
            raise ValueError(f"Theme WebP {wp} is {size_bytes} bytes, exceeds {MAX_WEBP_BYTES}")
        with Image.open(wp) as im:
            if im.format != "WEBP" or im.size != HERO_SIZE:
                raise ValueError(f"Theme WebP {wp} invalid format/size: {im.format} {im.size}")


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    raw_dir = repo_root / "assets" / "raw"

    # Ensure custom override directory exists
    custom_gitkeep = repo_root / "assets" / "custom" / ".gitkeep"
    custom_gitkeep.parent.mkdir(parents=True, exist_ok=True)
    if not custom_gitkeep.exists():
        custom_gitkeep.touch()

    # 1. Process 16:9 heroes
    hero_light_out = repo_root / "assets" / "heroes" / "hero_light.png"
    hero_dark_out = repo_root / "assets" / "heroes" / "hero_dark.png"
    hero_light_img = process_hero(raw_dir / "hero_light_gen.jpg", hero_light_out)
    hero_dark_img = process_hero(raw_dir / "hero_dark_gen.jpg", hero_dark_out)

    # 2. Process 12 stickers + manifest.json
    stickers_dir = repo_root / "assets" / "stickers"
    sticker_outputs: list[Path] = []
    manifest_entries: list[dict[str, str]] = []
    for name, label in STICKER_SPECS:
        src = raw_dir / "stickers" / f"{name}.webp"
        dst = stickers_dir / f"{name}.png"
        size = process_sticker(src, dst)
        sticker_outputs.append(dst)
        manifest_entries.append({"file": f"{name}.png", "label": label})
        print(f"Sticker {dst.name}: {size[0]}x{size[1]} RGBA")

    manifest_path = stickers_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps({"stickers": manifest_entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 3. Process theme plugin WebP wallpapers with bottom edge fade
    theme_assets_dir = repo_root / "theme-plugin" / "antigravity-gemini-theme" / "assets"
    home_light_webp = theme_assets_dir / "home-light.webp"
    home_dark_webp = theme_assets_dir / "home-dark.webp"

    light_size = save_theme_webp(blend_bottom_edge(hero_light_img, LIGHT_BG_RGB), home_light_webp)
    dark_size = save_theme_webp(blend_bottom_edge(hero_dark_img, DARK_BG_RGB), home_dark_webp)
    print(f"Theme WebP light: {light_size / 1024:.1f} KiB ({home_light_webp})")
    print(f"Theme WebP dark:  {dark_size / 1024:.1f} KiB ({home_dark_webp})")

    # 4. Self-verify all outputs
    verify_outputs(
        hero_paths=(hero_light_out, hero_dark_out),
        sticker_paths=sticker_outputs,
        manifest_path=manifest_path,
        webp_paths=(home_light_webp, home_dark_webp),
    )
    print("All generated assets verified successfully.")


if __name__ == "__main__":
    main()
