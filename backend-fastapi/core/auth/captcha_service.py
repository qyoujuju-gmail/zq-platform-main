#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
图形验证码服务 - 短信发码 / 账号登录校验

生成流程参考主流 Kaptcha 方案：
TextProducer → WordRenderer（旋转/间距/多彩描边）→ NoiseProducer（干扰线/噪点）
→ GimpyEngine（正弦波纹扭曲）→ Background + Border
"""
import base64
import hashlib
import math
import os
import random
import string
import uuid
from io import BytesIO
from typing import Sequence, Tuple

from fastapi import HTTPException, Request, status
from PIL import Image, ImageDraw, ImageFont

from app.config import settings
from utils.rate_limit import raise_rate_limit
from utils.redis import RedisClient

CAPTCHA_TTL = 300
CAPTCHA_IP_LIMIT = 30
CAPTCHA_IP_WINDOW = 600  # 10 分钟
CAPTCHA_LENGTH = 4
CAPTCHA_WIDTH = 132
CAPTCHA_HEIGHT = 44

# 排除易混淆字符（主流做法）
CAPTCHA_CHARS = (
    (string.ascii_uppercase + string.digits)
    .replace("O", "")
    .replace("0", "")
    .replace("I", "")
    .replace("1", "")
    .replace("L", "")
    .replace("S", "")
    .replace("5", "")
    .replace("Z", "")
    .replace("2", "")
)

FONT_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/verdanab.ttf",
    "C:/Windows/Fonts/tahomabd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "arial.ttf",
]

# 深色高对比字符色，保证人眼可辨
CHAR_COLORS: Sequence[Tuple[int, int, int]] = (
    (24, 72, 152),
    (168, 48, 36),
    (28, 112, 72),
    (96, 44, 132),
    (176, 96, 20),
    (20, 100, 128),
)

# 中等饱和度干扰线：可见但不至于糊字
NOISE_COLORS: Sequence[Tuple[int, int, int]] = (
    (130, 168, 210),
    (120, 178, 148),
    (200, 150, 120),
    (160, 140, 200),
    (170, 170, 185),
)

BG_THEMES: Sequence[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = (
    ((240, 246, 255), (252, 253, 255)),
    ((255, 246, 238), (255, 252, 248)),
    ((238, 250, 244), (250, 255, 252)),
    ((246, 240, 252), (252, 250, 255)),
)


def _redis_key(suffix: str) -> str:
    return f"auth:captcha:{suffix}"


def _hash_answer(answer: str) -> str:
    pepper = settings.JWT_SECRET_KEY
    return hashlib.sha256(f"{answer.lower()}{pepper}".encode("utf-8")).hexdigest()


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if not os.path.isfile(path):
            continue
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _lerp_color(
    start: Tuple[int, int, int],
    end: Tuple[int, int, int],
    ratio: float,
) -> Tuple[int, int, int]:
    return tuple(int(start[i] + (end[i] - start[i]) * ratio) for i in range(3))


def _create_background(width: int, height: int) -> Image.Image:
    """BackgroundProducer：柔和渐变底"""
    top, bottom = random.choice(BG_THEMES)
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(height - 1, 1)
        draw.line([(0, y), (width, y)], fill=_lerp_color(top, bottom, ratio))
    return image


def _draw_noise_points(draw: ImageDraw.ImageDraw, width: int, height: int) -> None:
    """NoiseProducer：适量噪点"""
    for _ in range(random.randint(55, 85)):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        tone = random.randint(175, 220)
        draw.point((x, y), fill=(tone, tone, tone))


def _draw_interference_lines(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    *,
    count: int,
    thick: bool = False,
) -> None:
    """NoiseProducer：直线 + 正弦曲线干扰（主流标配）"""
    for _ in range(count):
        color = random.choice(NOISE_COLORS)
        if random.random() < 0.55:
            x1, y1 = random.randint(0, width), random.randint(0, height)
            x2, y2 = random.randint(0, width), random.randint(0, height)
            draw.line(
                (x1, y1, x2, y2),
                fill=color,
                width=random.randint(1, 2 if thick else 1),
            )
        else:
            amplitude = random.uniform(1.8, 3.5)
            period = random.uniform(16, 28)
            phase = random.uniform(0, math.pi * 2)
            base_y = random.uniform(4, height - 4)
            points = [
                (
                    x,
                    int(base_y + amplitude * math.sin((x / period) * math.pi * 2 + phase)),
                )
                for x in range(0, width + 1, 2)
            ]
            draw.line(points, fill=color, width=1)


def _draw_char_with_stroke(
    draw: ImageDraw.ImageDraw,
    char: str,
    xy: Tuple[int, int],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: Tuple[int, int, int],
) -> None:
    """WordRenderer：白色描边 + 深色填充"""
    x, y = xy
    stroke = (255, 255, 255)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1)):
        draw.text((x + dx, y + dy), char, fill=stroke, font=font)
    draw.text(xy, char, fill=fill, font=font)


def _render_text_layer(text: str, width: int, height: int) -> Image.Image:
    """
    WordRenderer：适度旋转与字号变化，整体靠左排列
    """
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    char_count = len(text)
    char_spacing = 27
    start_x = 0

    for index, char in enumerate(text):
        font_size = random.randint(24, 29)
        font = _load_font(font_size)
        color = random.choice(CHAR_COLORS)
        angle = random.randint(-22, 22)

        try:
            bbox = font.getbbox(char)
            left, top, right, bottom = bbox
        except AttributeError:
            left, top, right, bottom = 0, 0, font_size // 2, font_size

        char_w = right - left
        char_h = bottom - top
        pad = 12
        box = Image.new("RGBA", (char_w + pad * 2, char_h + pad * 2), (0, 0, 0, 0))
        box_draw = ImageDraw.Draw(box)
        _draw_char_with_stroke(
            box_draw,
            char,
            (pad - left, pad - top),
            font,
            color,
        )

        rotated = box.rotate(
            angle,
            resample=Image.Resampling.BICUBIC,
            expand=True,
        )

        x = int(start_x + char_spacing * index + random.randint(-2, 2))
        y = random.randint(0, max(1, height - rotated.height - 5))
        layer.paste(rotated, (x, y), rotated)

    return layer


def _ripple_distort(image: Image.Image, amplitude: float, period: float) -> Image.Image:
    """
    GimpyEngine：正弦波纹扭曲（Kaptcha WaterRipple 同类效果）
    仅对文字层扭曲，背景保持清晰美观。
    """
    width, height = image.size
    src = image.load()
    dst_img = Image.new(image.mode, (width, height))
    dst = dst_img.load()
    phase_x = random.uniform(0, math.pi * 2)
    phase_y = random.uniform(0, math.pi * 2)

    for y in range(height):
        offset_x = amplitude * math.sin((2 * math.pi * y / period) + phase_x)
        for x in range(width):
            offset_y = amplitude * math.sin((2 * math.pi * x / period) + phase_y)
            src_x = int(min(max(x + offset_x, 0), width - 1))
            src_y = int(min(max(y + offset_y, 0), height - 1))
            dst[x, y] = src[src_x, src_y]

    return dst_img


def _compose_captcha(text: str) -> Image.Image:
    width, height = CAPTCHA_WIDTH, CAPTCHA_HEIGHT

    base = _create_background(width, height)
    bg_draw = ImageDraw.Draw(base)
    _draw_noise_points(bg_draw, width, height)
    _draw_interference_lines(bg_draw, width, height, count=random.randint(2, 4))

    text_layer = _render_text_layer(text, width, height)
    # 中等强度波纹：人眼可辨、机器不易识别
    text_layer = _ripple_distort(
        text_layer,
        amplitude=random.uniform(1.2, 2.0),
        period=random.uniform(20, 32),
    )
    base.paste(text_layer, (0, 0), text_layer)

    top_draw = ImageDraw.Draw(base)
    _draw_interference_lines(top_draw, width, height, count=random.randint(1, 2))
    top_draw.rectangle(
        [(0, 0), (width - 1, height - 1)],
        outline=(205, 214, 226),
        width=1,
    )
    return base


def _generate_image(text: str) -> str:
    image = _compose_captcha(text)
    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


class CaptchaService:
    """图形验证码生成与校验"""

    @classmethod
    async def _check_ip_limit(cls, ip: str) -> None:
        redis = await RedisClient.get_client()
        key = _redis_key(f"ip:{ip}")

        current = await redis.get(key)
        if current and int(current) > CAPTCHA_IP_LIMIT:
            raise_rate_limit(
                await redis.ttl(key),
                fallback_window=CAPTCHA_IP_WINDOW,
            )

        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, CAPTCHA_IP_WINDOW)
        if count > CAPTCHA_IP_LIMIT:
            raise_rate_limit(
                await redis.ttl(key),
                fallback_window=CAPTCHA_IP_WINDOW,
            )

    @classmethod
    async def create(cls, request: Request) -> Tuple[str, str]:
        """生成验证码，返回 (captcha_id, image_base64)"""
        from utils.client_info import get_client_info

        client_info = get_client_info(request)
        await cls._check_ip_limit(client_info["login_ip"])

        answer = "".join(random.choices(CAPTCHA_CHARS, k=CAPTCHA_LENGTH))
        captcha_id = uuid.uuid4().hex
        image_base64 = _generate_image(answer)

        redis = await RedisClient.get_client()
        await redis.set(
            _redis_key(captcha_id),
            _hash_answer(answer),
            ex=CAPTCHA_TTL,
        )
        return captcha_id, image_base64

    @classmethod
    async def verify(
        cls,
        captcha_id: str,
        captcha_code: str,
        *,
        consume: bool = True,
    ) -> bool:
        """校验图形验证码，默认一次性消费（不区分大小写）"""
        if not captcha_id or not captcha_code:
            return False

        redis = await RedisClient.get_client()
        key = _redis_key(captcha_id)
        stored_hash = await redis.get(key)
        if not stored_hash:
            return False

        valid = stored_hash == _hash_answer(captcha_code.strip())
        if valid and consume:
            await redis.delete(key)
        return valid

    @classmethod
    async def assert_valid(
        cls,
        captcha_id: str,
        captcha_code: str,
    ) -> None:
        if not await cls.verify(captcha_id, captcha_code, consume=True):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="图形验证码错误或已过期",
            )
