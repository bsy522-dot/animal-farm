"""PWA 아이콘 생성 스크립트.
ComfyUI z_image_turbo 사용 (512x512) → Pillow로 192/180/512 리사이즈 + maskable padding.
실패 시 Pillow 절차생성 폴백.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

COMFY_URL = "http://127.0.0.1:8188"
OUT_DIR = Path("D:/AI/04_게임/동물농장/_assets/icons")
OUT_DIR.mkdir(parents=True, exist_ok=True)

POSITIVE = (
    "cute cartoon farm logo, cow chicken pig with sun and crops, "
    "vibrant green theme, square icon, clean composition, no text, "
    "app icon style, centered subject, soft shading, friendly mascot, "
    "korean farm tycoon, generous safe-zone padding, professional game logo"
)
NEGATIVE = (
    "text, letters, watermark, signature, low quality, blurry, "
    "busy background, photorealistic, gore, dark, scary, multiple panels"
)

WORKFLOW = {
    "3": {"class_type": "KSampler", "inputs": {
        "seed": 42424242, "steps": 8, "cfg": 1.0,
        "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0,
        "model": ["11", 0], "positive": ["6", 0],
        "negative": ["7", 0], "latent_image": ["5", 0]}},
    "11": {"class_type": "UNETLoader", "inputs": {
        "unet_name": "z_image_turbo_bf16.safetensors",
        "weight_dtype": "default"}},
    "12": {"class_type": "CLIPLoader", "inputs": {
        "clip_name": "qwen_3_4b.safetensors",
        "type": "qwen_image"}},
    "13": {"class_type": "VAELoader", "inputs": {
        "vae_name": "flux2_vae.safetensors"}},
    "5": {"class_type": "EmptyLatentImage", "inputs": {
        "width": 512, "height": 512, "batch_size": 1}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {
        "text": POSITIVE, "clip": ["12", 0]}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {
        "text": NEGATIVE, "clip": ["12", 0]}},
    "8": {"class_type": "VAEDecode", "inputs": {
        "samples": ["3", 0], "vae": ["13", 0]}},
    "10": {"class_type": "SaveImage", "inputs": {
        "images": ["8", 0], "filename_prefix": "pwa_icon_animal_farm"}},
}


def comfy_generate():
    """ComfyUI POST /prompt → poll history → fetch image. 90초 타임아웃."""
    payload = json.dumps({"prompt": WORKFLOW}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt", data=payload,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            resp = json.loads(r.read())
    except (urllib.error.URLError, urllib.error.HTTPError) as e:
        print(f"[ComfyUI] queue 실패: {e}", file=sys.stderr)
        return None

    prompt_id = resp.get("prompt_id")
    if not prompt_id:
        print(f"[ComfyUI] prompt_id 없음: {resp}", file=sys.stderr)
        return None
    print(f"[ComfyUI] queued prompt_id={prompt_id}, polling...")

    deadline = time.time() + 480
    while time.time() < deadline:
        time.sleep(2)
        try:
            with urllib.request.urlopen(
                f"{COMFY_URL}/history/{prompt_id}", timeout=5) as r:
                hist = json.loads(r.read())
        except Exception:
            continue
        entry = hist.get(prompt_id)
        if not entry:
            continue
        outputs = entry.get("outputs", {}).get("10", {})
        images = outputs.get("images", [])
        if images:
            img_info = images[0]
            url = (f"{COMFY_URL}/view?filename={img_info['filename']}"
                   f"&subfolder={img_info.get('subfolder','')}"
                   f"&type={img_info.get('type','output')}")
            try:
                with urllib.request.urlopen(url, timeout=10) as r:
                    data = r.read()
                from io import BytesIO
                img = Image.open(BytesIO(data)).convert("RGB")
                print(f"[ComfyUI] 생성 성공: {img.size}")
                return img
            except Exception as e:
                print(f"[ComfyUI] 이미지 fetch 실패: {e}", file=sys.stderr)
                return None
    print("[ComfyUI] 타임아웃 (90s)", file=sys.stderr)
    return None


def fallback_pillow():
    """ComfyUI 실패/타임아웃 시 Pillow 절차생성.

    구성: 단색 배경 (#4a7c3f) + 부드러운 라디얼 글로우 (대각선 50%까지만)
    + 태양 + 동물 3마리 + 작물 3개. 배경은 모서리도 #4a7c3f 보장.
    """
    print("[Fallback] Pillow 절차생성 시작")
    size = 512
    # 배경 완전 단색 (#4a7c3f) — 모서리 어둡게 안 함
    img = Image.new("RGB", (size, size), "#4a7c3f")
    draw = ImageDraw.Draw(img)

    # 부드러운 중앙 글로우 (밝은 사지 톤) — 라디얼이지만 단색 위에 50% 알파로
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    cx, cy = size // 2, size // 2
    max_r = size // 2
    for r in range(max_r, 0, -3):
        ratio = r / max_r
        alpha = int(80 * (1 - ratio))  # 중앙 ~80, 가장자리 0
        glow_draw.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(0x9c, 0xc8, 0x6f, alpha))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)

    # 태양 (오른쪽 위)
    draw.ellipse([size - 150, 35, size - 35, 150],
                 fill="#f5c542", outline="#f5edd6", width=5)
    # 햇살 (8방향 짧은 선)
    sun_cx, sun_cy = size - 92, 92
    import math
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        x1 = sun_cx + math.cos(rad) * 70
        y1 = sun_cy + math.sin(rad) * 70
        x2 = sun_cx + math.cos(rad) * 95
        y2 = sun_cy + math.sin(rad) * 95
        draw.line([x1, y1, x2, y2], fill="#f5c542", width=6)

    # 풀밭 라인 (하단)
    grass_top = size - 140
    draw.rectangle([0, grass_top, size, size], fill="#2d5a1e")
    # 풀잎
    for x in range(20, size, 30):
        draw.polygon([(x, grass_top), (x + 8, grass_top - 18),
                      (x + 16, grass_top)], fill="#5a9437")

    # 동물 이모지 (Segoe UI Emoji)
    try:
        animal_font = ImageFont.truetype("seguiemj.ttf", 130)
    except Exception:
        animal_font = ImageFont.load_default()

    # 중앙 80% safe-zone 안에 큰 동물 3마리
    draw.text((70, 175), "🐄", font=animal_font, embedded_color=True)
    draw.text((200, 175), "🐔", font=animal_font, embedded_color=True)
    draw.text((340, 175), "🐖", font=animal_font, embedded_color=True)

    return img


def add_safe_zone_padding(img, target_size, padding_ratio=0.10):
    """maskable safe-zone: 중앙 80%에 그래픽 두고 가장자리 10% 여백 추가.

    원본 그래픽을 80% 크기로 축소하고 단색 배경 위에 합성.
    """
    img = img.convert("RGB")
    inner = int(target_size * (1 - 2 * padding_ratio))
    img_resized = img.resize((inner, inner), Image.LANCZOS)
    canvas = Image.new("RGB", (target_size, target_size), "#4a7c3f")
    offset = (target_size - inner) // 2
    canvas.paste(img_resized, (offset, offset))
    return canvas


def main():
    raw = comfy_generate()
    if raw is None:
        raw = fallback_pillow()

    # Save 512 (with safe-zone padding for maskable)
    icon_512 = add_safe_zone_padding(raw, 512, padding_ratio=0.10)
    p512 = OUT_DIR / "icon-512.png"
    icon_512.save(p512, "PNG", optimize=True)

    # 192
    icon_192 = add_safe_zone_padding(raw, 192, padding_ratio=0.10)
    p192 = OUT_DIR / "icon-192.png"
    icon_192.save(p192, "PNG", optimize=True)

    # 180 apple-touch-icon (no padding 필요 — iOS는 mask 안 함)
    apple_raw = raw.resize((180, 180), Image.LANCZOS)
    p180 = OUT_DIR / "apple-touch-icon.png"
    apple_raw.save(p180, "PNG", optimize=True)

    for p in (p192, p512, p180):
        kb = os.path.getsize(p) / 1024
        print(f"  {p.name}: {kb:.1f} KB")

    return 0


if __name__ == "__main__":
    sys.exit(main())
