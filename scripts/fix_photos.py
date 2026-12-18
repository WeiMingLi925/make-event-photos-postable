#!/usr/bin/env python3
"""Rescue event photos for press and social: projected text, perspective, and people."""

import argparse
from copy import copy
import hashlib
import io
from itertools import combinations
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from unicodedata import normalize

try:
    import cv2
    import numpy as np
    from PIL import Image, ImageCms, ImageOps, __version__ as pillow_version
except (ImportError, OSError) as error:
    if __name__ != "__main__":
        raise
    raise SystemExit(
        f"Could not load the image dependencies: {error}\n"
        "Set up the project's Python environment using the README quick start."
    ) from None


if __package__:
    from . import event_match
    from .event_files import (EventFiles, MAX_PLAN_BYTES, ReferenceMismatch, open_regular_file,
                              unique_plan_object, validate_text_check)
else:
    import event_match
    from event_files import (EventFiles, MAX_PLAN_BYTES, ReferenceMismatch, open_regular_file,
                             unique_plan_object, validate_text_check)


MAX_SCAN_PHOTOS = 64
FORMATS = {".jpeg": "JPEG", ".jpg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 32_000_000
MAX_ICC_BYTES = 1024 * 1024
MAX_FACE_STRETCH = 0.04
CLIPPED_LEVEL = 250
HIGHLIGHT_CEILING = 0.97
MAX_CAST_EASE = 0.12
CROP_MARGIN = 0.06
MAX_CROP_UPSCALE = 1.25
# name, aspect ratio, delivered size (None keeps the cropped pixels), intended use
CROPS = (
    ("press_3x2", 3 / 2, None, "Press release, website"),
    ("portrait_4x5", 4 / 5, (1080, 1350), "Instagram, Facebook, Threads, LinkedIn portrait post"),
    ("square_1x1", 1.0, (1080, 1080), "Square post on any channel"),
    ("link_1.91x1", 1.91, (1200, 628), "LinkedIn or Facebook landscape post, link preview"),
)
MAX_REPEATED_REGIONS = 32
SAVE_OPTIONS = {"JPEG": {"quality": 95, "subsampling": 0}, "WEBP": {"quality": 95}}
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))


def open_photo(path, expected_sha256=None, *, with_digest=False):
    expected_format = FORMATS[path.suffix.lower()]
    if path.is_symlink():
        raise ValueError("symbolic link")
    with open(path, "rb", opener=open_regular_file) as data:
        info = os.fstat(data.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("not a regular file")
        if info.st_size > MAX_FILE_BYTES:
            raise ValueError("file exceeds 64 MiB")
        if expected_sha256 is not None or with_digest:
            # Decode exactly the bytes the transcription was checked against.
            contents = data.read(MAX_FILE_BYTES + 1)
            if len(contents) > MAX_FILE_BYTES:
                raise ValueError("file exceeds 64 MiB")
            digest = hashlib.sha256(contents).hexdigest()
            if expected_sha256 is not None and digest != expected_sha256:
                raise ReferenceMismatch("reference photo changed since transcription; check the slide again")
            data = io.BytesIO(contents)
        with Image.open(data, formats=[expected_format]) as source:
            photo = decode_photo(source, expected_format)
            return (photo, digest) if with_digest else photo


def decode_photo(source, expected_format):
    if source.format != expected_format or getattr(source, "is_animated", False):
        raise ValueError("unsupported image format or animation")
    width, height = source.size
    if min(width, height) < 32:
        raise ValueError("image is smaller than 32 pixels on one side")
    if width * height > MAX_PIXELS:
        raise ValueError("image exceeds 32 megapixels")
    if source.mode not in {"RGB", "L", "CMYK", "P", "LA", "RGBA"}:
        raise ValueError(f"unsupported pixel mode: {source.mode}")
    profile = source.info.get("icc_profile")
    if profile and len(profile) > MAX_ICC_BYTES:
        raise ValueError("ICC profile exceeds 1 MiB")
    photo = ImageOps.exif_transpose(source)
    if "A" in photo.getbands() or "transparency" in photo.info:
        if photo.convert("RGBA").getchannel("A").getextrema()[0] < 255:
            raise ValueError("transparent image")
        photo = photo.convert("RGB")
    if profile:
        if photo.mode == "P":
            photo = photo.convert("RGB")
        photo = ImageCms.profileToProfile(
            photo, io.BytesIO(profile), SRGB, outputMode="RGB"
        )
    return np.array(photo.convert("RGB"))


def thumbnail(rgb, limit):
    h, w = rgb.shape[:2]
    scale = min(1, limit / max(h, w))
    return cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))),
                      interpolation=cv2.INTER_AREA)


def straighten_angle(rgb):
    small = thumbnail(rgb, 1000)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    height, width = gray.shape
    lines = cv2.HoughLinesP(edges, 1, np.pi / 360, threshold=45,
                            minLineLength=max(30, width // 4), maxLineGap=12)
    if lines is None or not len(lines):
        return 0.0, "no long straight lines found"
    candidates = []
    for x1, y1, x2, y2 in np.asarray(lines).reshape(-1, 4):
        if x2 < x1:
            x1, y1, x2, y2 = x2, y2, x1, y1
        angle = math.degrees(math.atan2(int(y2) - int(y1), int(x2) - int(x1)))
        if abs(angle) <= 6:
            candidates.append((angle, (int(y1) + int(y2)) / 2))
    if len(candidates) < 3:
        return 0.0, f"near-horizontal lines found: {len(candidates)}; 3 are needed"
    angles, rows = np.asarray(candidates).T
    angle = float(np.median(angles))
    agree = np.abs(angles - angle) <= 0.45
    if agree.mean() < 0.75:
        return 0.0, f"lines disagree: {agree.mean():.0%} share one angle; 75% is needed"
    if np.ptp(rows[agree]) < 0.20 * height:
        return 0.0, "agreeing lines sit in one narrow band of the frame"
    if abs(angle) < 0.35:
        return 0.0, f"already level: measured tilt {angle:.2f} degrees is under 0.35"
    if abs(angle) > 2.5:
        return 0.0, f"measured tilt {angle:.2f} degrees is over the 2.5 degree automatic limit"
    return angle, "straightened along near-horizontal lines"


def rotate_crop(rgb, angle):
    h, w = rgb.shape[:2]
    center = ((w - 1) / 2, (h - 1) / 2)
    radians = math.radians(abs(angle))
    # Zoom uniformly just enough to keep rotated corners inside the source.
    zoom = math.cos(radians) + math.sin(radians) * max(w / h, h / w)
    if zoom > 1.07:
        return rgb, 0.0
    matrix = cv2.getRotationMatrix2D(center, angle, zoom)
    return cv2.warpAffine(rgb, matrix, (w, h), flags=cv2.INTER_LINEAR), angle


def fit_translated_crop(frame, protected, extent):
    """Find the largest same-aspect crop that fits the frame and marked points."""
    frame = frame.astype(np.float64)
    sides = np.roll(frame, -1, axis=0) - frame
    normals = np.column_stack((sides[:, 1], -sides[:, 0]))
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    axes = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]])

    # Each inequality bounds the crop center (x, y) and its scale. Frame
    # edges constrain the outer corners, while marked points must fit inside.
    inside_frame = np.column_stack((normals, np.abs(normals) @ extent / 2))
    keep_points = np.column_stack((axes, -np.abs(axes) @ extent / 2))
    constraints = np.vstack((inside_frame, keep_points, [0, 0, 1]))
    limits = np.r_[np.sum(normals * frame, axis=1), np.min(protected @ axes.T, axis=0), 1]
    best = None
    # A maximum of this linear system lies at a vertex, where three bounds
    # meet. The problem has a fixed number of bounds for any image size.
    for i, j, k in combinations(range(len(limits)), 3):
        indices = [i, j, k]
        try:
            candidate = np.linalg.solve(constraints[indices], limits[indices])
        except np.linalg.LinAlgError:
            continue
        if (best is None or candidate[2] > best[2]) and np.all(constraints @ candidate <= limits + 1e-5):
            best = candidate
    return best


def face_stretch(transform, points):
    """Measure how much the local warp stretches one axis more than another."""
    depth = points @ transform[2, :2] + transform[2, 2]
    if np.any(np.abs(depth) < 1e-6):
        return math.inf
    destination = (points @ transform[:2, :2].T + transform[:2, 2]) / depth[:, None]
    gradients = (transform[:2, :2] - destination[:, :, None] * transform[2, :2]) / depth[:, None, None]
    scales = np.linalg.svd(gradients, compute_uv=False)
    return float(np.max(scales[:, 0] / np.maximum(scales[:, 1], 1e-12) - 1))


def perspective_for_faces(source, rectangle, strength, face_points):
    if not len(face_points):
        target = (source + strength * (rectangle - source)).astype(np.float32)
        return cv2.getPerspectiveTransform(source, target), strength, None
    # First try modest changes to the target rectangle's aspect ratio. These
    # keep its edges level and may preserve the marked face at full strength.
    aspect_ratios = (1, 1.02, 1 / 1.02, 1.04, 1 / 1.04, 1.06, 1 / 1.06, 1.08, 1 / 1.08)
    center = rectangle.mean(axis=0)
    for candidate in strength * np.linspace(1.0, 0.05, 20):
        target = (source + candidate * (rectangle - source)).astype(np.float32)
        transform = cv2.getPerspectiveTransform(source, target)
        for ratio in aspect_ratios:
            scale = math.sqrt(ratio)
            reshape = np.diag((scale, 1 / scale, 1.0))
            reshape[:2, 2] = (1 - np.diag(reshape)[:2]) * center
            adjusted = reshape @ transform
            stretch = face_stretch(adjusted, face_points)
            if stretch <= MAX_FACE_STRETCH:
                return adjusted, float(candidate), stretch
    raise ValueError("perspective correction would stretch a marked face; reduce --perspective-strength")


def correct_perspective(rgb, corners, strength, keep_points=(), faces=()):
    h, w = rgb.shape[:2]
    extent = np.array([w - 1, h - 1], dtype=np.float32)
    source = np.asarray(corners, dtype=np.float32).reshape(4, 2) * extent / 100
    if cv2.contourArea(source) < 0.01 * w * h:
        raise ValueError("perspective reference is too small; choose a larger flat rectangle")

    edges = np.linalg.norm(np.roll(source, -1, axis=0) - source, axis=1)
    half_size = np.array([(edges[0] + edges[2]) / 4, (edges[1] + edges[3]) / 4])
    directions = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype=np.float32)
    rectangle = source.mean(axis=0) + directions * half_size
    face_samples = []
    for left, top, right, bottom in faces:
        face_samples.extend(rectangle_corners((left, top, right, bottom)))
        face_samples.append(((left + right) / 2, (top + bottom) / 2))
    face_points = np.array(face_samples, dtype=np.float64).reshape(-1, 2) * extent / 100
    transform, applied_strength, stretch = perspective_for_faces(source, rectangle, strength, face_points)

    # A vanishing line through the source would fold part of the image.
    input_corners = (directions + 1) * extent / 2
    denominators = input_corners @ transform[2, :2] + transform[2, 2]
    if np.any(np.abs(denominators) < 1e-6) or not np.all(denominators * denominators[0] > 0):
        raise ValueError("perspective correction is too strong; reduce --perspective-strength")
    try:
        inverse = np.linalg.inv(transform)
    except np.linalg.LinAlgError as error:
        raise ValueError("perspective reference does not define a usable correction") from error
    center = cv2.perspectiveTransform((extent / 2).reshape(1, 1, 2), transform)[0, 0]

    # Fit a same-aspect crop around the transformed center using only source pixels.
    low, high = 0.0, 1.0
    for _ in range(24):
        fraction = (low + high) / 2
        crop = center + directions * extent * (fraction / 2)
        denominators = crop @ inverse[2, :2] + inverse[2, 2]
        relative = cv2.perspectiveTransform(crop[None, :, :], inverse)[0]
        if (np.all(denominators * denominators[0] > 0) and
                np.all(relative >= 0) and np.all(relative <= extent)):
            low = fraction
        else:
            high = fraction
    points = np.asarray([*np.asarray(corners).reshape(-1, 2), *keep_points, *face_samples],
                        dtype=np.float32) * extent / 100
    framed = cv2.perspectiveTransform(points[None], transform)[0]
    crop_half_size = extent * (low / 2)
    if low < 0.68 or np.any(np.abs(framed - center) > crop_half_size + 2 * low):
        frame = cv2.perspectiveTransform(input_corners[None], transform)[0]
        fit = fit_translated_crop(frame, framed, extent)
        if fit is None or fit[2] < 0.68:
            raise ValueError("perspective crop would trim the screen or speaker; reduce --perspective-strength")
        center, low = fit[:2], fit[2]
    origin = center - extent * (low / 2)
    scale = 1 / low
    crop_matrix = np.array([[scale, 0, -scale * origin[0]],
                            [0, scale, -scale * origin[1]], [0, 0, 1]])
    transform = crop_matrix @ transform
    framed = cv2.perspectiveTransform(points[None], transform)[0]
    if np.any(framed < -2) or np.any(framed > extent + 2):
        raise ValueError("perspective crop would trim the screen or speaker; reduce --perspective-strength")
    corrected = cv2.warpPerspective(rgb, transform, (w, h),
                                   flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    return corrected, applied_strength, stretch


def neutral_gains(sample, gray):
    rgb = sample.astype(np.float32)
    low_chroma = rgb.max(axis=2) - rgb.min(axis=2)
    neutral = (gray >= 110) & (gray <= 235) & (low_chroma <= 29)
    if neutral.mean() < 0.08:
        return np.ones(3, dtype=np.float32)
    white = np.median(rgb[neutral], axis=0)
    return np.clip((white.mean() / white) ** 0.75, 0.94, 1.06)


def load_face_detector():
    classifier = getattr(cv2, "CascadeClassifier", None)
    cascade_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if classifier is None or cascade_dir is None:
        return None
    cascade = Path(cascade_dir) / "haarcascade_frontalface_default.xml"
    if not cascade.is_file():
        return None
    try:
        detector = classifier(str(cascade))
    except cv2.error:
        return None
    return None if detector.empty() else detector


def find_faces(rgb, detector):
    small = thumbnail(rgb, 1200)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    detected = detector.detectMultiScale(
        cv2.equalizeHist(gray), scaleFactor=1.1, minNeighbors=7, minSize=(38, 38)
    )
    height, width = rgb.shape[:2]
    scale = np.array([width, height, width, height]) / [
        small.shape[1], small.shape[0], small.shape[1], small.shape[0]
    ]
    return np.rint(np.asarray(detected).reshape(-1, 4) * scale).astype(int)


def lift_faces(luma, faces):
    if not len(faces):
        return luma, 0
    mask = np.zeros_like(luma)
    lifted = 0
    for x, y, w, h in faces:
        center = luma[y + h // 4:y + 3 * h // 4, x + w // 4:x + 3 * w // 4]
        if not center.size or not 0.12 <= np.median(center) <= 0.58:
            continue
        x0, x1 = max(0, x - w // 4), min(luma.shape[1], x + w + w // 4)
        y0, y1 = max(0, y - h // 4), min(luma.shape[0], y + h + h // 4)
        yy, xx = np.ogrid[y0:y1, x0:x1]
        radius = ((xx - x - w / 2) / (0.70 * w)) ** 2 + ((yy - y - h / 2) / (0.72 * h)) ** 2
        region = mask[y0:y1, x0:x1]
        np.maximum(region, np.clip(1 - radius, 0, 1) ** 2, out=region)
        lifted += 1
    return luma + 0.25 * mask * luma * (1 - luma) ** 2, lifted


def region_pixels(region, shape):
    height, width = shape[:2]
    x0, y0, x1, y1 = region
    bounds = tuple(round(value * size / 100)
                   for value, size in zip((x0, y0, x1, y1), (width, height, width, height)))
    left, top, right, bottom = bounds
    if right - left < 3 or bottom - top < 3:
        raise ValueError("selected region is too small for this photo")
    return bounds


def rectangle_corners(rectangle):
    left, top, right, bottom = rectangle
    return (left, top), (right, top), (right, bottom), (left, bottom)


def subject_weight(shape):
    y = np.linspace(-1, 1, shape[0], dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, shape[1], dtype=np.float32)
    return np.clip(1 - x * x - y * y, 0, 1)


def lift_subject(luma, subject, strength, peak=None):
    left, top, right, bottom = region_pixels(subject, luma.shape)
    patch = luma[top:bottom, left:right]
    lift = 1.6 * strength * subject_weight(patch.shape) * patch * (1 - patch) ** 3
    if peak is not None:
        # A luma lift raises every RGB channel equally, so the brightest channel sets the headroom.
        lift = np.minimum(lift, np.clip(HIGHLIGHT_CEILING - peak, 0, None))
    patch += lift


def colored_light_share(patch):
    """Share of pixels where colored light has pushed one channel to its limit."""
    pixels = patch.astype(np.int16)
    spread = pixels.max(axis=2) - pixels.min(axis=2)
    return float(((pixels.max(axis=2) >= CLIPPED_LEVEL) & (spread > 64)).mean())


def ease_subject_cast(channels, subject, share, strength):
    """Pull chroma slightly toward neutral where colored stage light has clipped the subject."""
    amount = MAX_CAST_EASE * min(1.0, strength) * float(np.clip((share - 0.03) / 0.12, 0, 1))
    if amount <= 0:
        return 0.0
    left, top, right, bottom = region_pixels(subject, channels.shape)
    scale = 1 - amount * subject_weight((bottom - top, right - left))
    for channel in (1, 2):
        chroma = channels[top:bottom, left:right, channel].astype(np.float32)
        channels[top:bottom, left:right, channel] = np.clip(
            np.rint(128 + (chroma - 128) * scale), 0, 255).astype(np.uint8)
    return amount


def clipped_percent(rgb, box):
    left, top, right, bottom = box
    patch = rgb[top:bottom, left:right]
    if not patch.size:
        return 0.0
    return round(float((patch.max(axis=2) >= CLIPPED_LEVEL).mean()) * 100, 1)


def outline_has_crossings(points):
    def side(a, b, c):
        ab, ac = b - a, c - a
        return ab[0] * ac[1] - ab[1] * ac[0]

    edges = list(zip(points, np.roll(points, -1, axis=0)))
    for i, (a, b) in enumerate(edges):
        for j in range(i + 2, len(edges)):
            if i == 0 and j == len(edges) - 1:
                continue
            c, d = edges[j]
            if (np.maximum(np.minimum(a, b), np.minimum(c, d))
                    > np.minimum(np.maximum(a, b), np.maximum(c, d))).any():
                continue
            if side(a, b, c) * side(a, b, d) <= 0 and side(c, d, a) * side(c, d, b) <= 0:
                return True
    return False


def screen_points(outline, shape):
    height, width = shape[:2]
    scale = np.array([width - 1, height - 1]) / 100
    return (np.asarray(outline, dtype=np.float32).reshape(-1, 2) * scale).astype(np.float32)


def screen_mask(points, x, y, w, h):
    mask = np.zeros((h, w), dtype=np.uint8)
    local = np.rint(points - (x, y)).astype(np.int32)
    cv2.fillPoly(mask, [local], 1)
    return mask


def screen_weight(clearance, feather, x, y, protected):
    h, w = clearance.shape
    fade = np.clip((clearance - 1) / feather, 0, 1)
    amount = fade * fade * (3 - 2 * fade)
    for left, top, right, bottom in protected:
        margin_x, margin_y = (right - left) / 8, (bottom - top) / 8
        if (right + margin_x < x or left - margin_x >= x + w or
                bottom + margin_y < y or top - margin_y >= y + h):
            continue
        dx = abs((2 * np.arange(x, x + w) - left - right) / (right - left))
        dy = abs((2 * np.arange(y, y + h) - top - bottom) / (bottom - top))
        amount *= np.clip((np.maximum(dy[:, None], dx) - 1) / 0.25, 0, 1)
    return amount


def adjust_screen(rgb, screen, white_region, text_strength, protected, glare_strength=0.0):
    points = np.rint(screen_points(screen, rgb.shape)).astype(np.int32)
    if cv2.contourArea(points) < 9:
        raise ValueError("screen selection is too small for this photo")
    x, y, w, h = cv2.boundingRect(points)
    mask = screen_mask(points, x, y, w, h)
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    if white_region is not None:
        left, top, right, bottom = region_pixels(white_region, rgb.shape)
        sample = rgb[top:bottom, left:right].reshape(-1, 3)
        sampled = mask[top - y:bottom - y, left - x:right - x]
        if sampled.size != len(sample) or not sampled.all():
            raise ValueError("screen white sample must be fully inside the screen area")
        valid = sample[(sample.max(axis=1) < 250) & (sample.min(axis=1) >= 35)]
        if len(valid) < max(9, len(sample) // 2):
            raise ValueError("screen white sample must be bright and retain detail in all channels")
        white = np.median(valid, axis=0)
        white_luma = white @ weights
        gains = np.clip(white_luma / white, 0.55, 1.85).astype(np.float32)
        fill = float(np.clip((212 - white_luma) / 75, 0, 0.45))
        cast = float(np.clip((np.ptp(white) - 30) / 45, 0, 1))

    # Expand the last part of the tonal range where faint characters can
    # remain. This is a monotonic tone curve: equal source values stay equal.
    glare_curve = None
    if glare_strength:
        patch = thumbnail(rgb[y:y + h, x:x + w], 512)
        gray = cv2.cvtColor(patch, cv2.COLOR_RGB2GRAY)
        sample_mask = cv2.resize(mask, (patch.shape[1], patch.shape[0]),
                                 interpolation=cv2.INTER_NEAREST).astype(bool)
        if sample_mask.any():
            white = float(np.percentile(gray[sample_mask], 92))
            if white >= 190:
                glare_curve = (
                    (0, white - 110, white - 54, white - 22, white - 2, 256),
                    (0, white - 110, white - 81, white - 52, white - 2, 256),
                )

    background = None
    sigma = 0.0
    if text_strength:
        gray = cv2.cvtColor(rgb[y:y + h, x:x + w], cv2.COLOR_RGB2GRAY)
        sigma = float(np.clip(min(w, h) / 170, 1.1, 4.5))
        ink_strength = max(0, (text_strength - 0.65) / 0.35)
        if ink_strength:
            sigma *= 1 + 0.35 * ink_strength
        background = cv2.GaussianBlur(gray, (0, 0), sigma)
    distance = cv2.distanceTransform(np.pad(mask, 1), cv2.DIST_L2, 3)[1:-1, 1:-1]
    feather = max(4, round(min(w, h) * 0.025))
    rows_per_block = max(1, 1_000_000 // w)
    for start in range(0, h, rows_per_block):
        stop = min(start + rows_per_block, h)
        patch = rgb[y + start:y + stop, x:x + w]
        original = patch.astype(np.float32)
        light = original @ weights
        clearance = distance[start:stop]
        amount = screen_weight(clearance, feather, x, y + start, protected)

        adjusted = original.copy()
        if white_region is not None:
            balanced = original * gains
            ratio = light / np.maximum(balanced @ weights, 1)
            balanced *= ratio[..., None]
            balanced += (fill * light * (1 - light / 255))[..., None]
            # Clipped highlights have no reliable white balance.
            peak = original.max(axis=2)
            low = original.min(axis=2)
            chroma = peak - low
            headroom = (255 - peak) / 28
            if cast:
                # One channel can approach clipping in a strongly tinted
                # projection while the other two still carry useful detail.
                middle = original.sum(axis=2) - peak - low
                headroom = np.maximum(headroom, cast * (255 - middle) / 42)
                chroma = (1 - cast) * chroma + cast * np.ptp(balanced, axis=2)
            # Preserve deliberately saturated graphics and the projection's highlights.
            color_weight = amount * np.clip(headroom, 0, 1)
            color_weight *= np.clip((155 - chroma) / 80, 0.35, 1)
            adjusted += (balanced - original) * color_weight[..., None]
        if glare_curve is not None:
            glare_delta = np.interp(light, *glare_curve).astype(np.float32) - light
            adjusted += (amount * glare_strength * glare_delta)[..., None]
        if background is not None:
            # Amplify existing stroke contrast at the input resolution.
            # Taper hard edges and stay away from the projector frame.
            detail = light - background[start:stop]
            magnitude = abs(detail)
            detail = np.sign(detail) * np.maximum(magnitude - 1.5, 0)
            # At high strengths, recover more of a low-contrast dark stroke
            # without increasing the brightness of its neighboring pixels.
            dark_detail = np.minimum(detail, 0) * ink_strength
            contrast = text_strength * np.clip(1.25 * detail + 1.35 * dark_detail,
                                               -18 - 12 * ink_strength, 7)
            contrast *= np.clip((54 - magnitude) / 28, 0, 1)
            text_weight = amount * np.clip((clearance - 2 * sigma) / (3 * sigma), 0, 1)
            adjusted += (text_weight * contrast)[..., None]
        patch[:] = np.clip(np.rint(adjusted), 0, 255).astype(np.uint8)
    return glare_curve is not None


def fit_slide_colors(projected, photographed, mask):
    small = thumbnail(projected, 448)
    h, w = small.shape[:2]
    observed = cv2.resize(photographed, (w, h), interpolation=cv2.INTER_AREA)
    valid = cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA) == 255
    valid = cv2.erode(valid.astype(np.uint8), np.ones((5, 5), np.uint8),
                      borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    if np.count_nonzero(valid) < 32:
        raise ValueError("slide needs a larger visible screen area for color matching")

    # Compare softened patches so blurred letters and small alignment errors
    # have less influence on the estimated projector gain and black level.
    reference = cv2.GaussianBlur(small, (0, 0), 1.1)[valid].astype(np.float32)
    observed = cv2.GaussianBlur(observed, (0, 0), 1.1)[valid].astype(np.float32)
    center = np.median(reference, axis=0)
    contrast = reference - center
    robust_weights = np.ones_like(reference)
    for _ in range(3):
        weights = robust_weights / robust_weights.sum(axis=0)
        x = contrast - np.sum(weights * contrast, axis=0)
        y = observed - np.sum(weights * observed, axis=0)
        variation = np.sum(weights * x * x, axis=0)
        # Flat slides still have a measurable field color, even when the
        # existing photo offers little information about their black level.
        slope = np.sum(weights * x * y, axis=0) / np.maximum(variation, 1)
        gain = np.where(variation >= 24, np.clip(slope, 0.22, 1.5), 0.6)
        offset = np.median(observed - reference * gain, axis=0)
        residual = observed - (reference * gain + offset)
        robust_weights = np.minimum(1, 12 / np.maximum(abs(residual), 1))

    rows, cols = np.nonzero(valid)
    axes = np.column_stack((np.ones_like(rows), 2 * cols / (w - 1) - 1, 2 * rows / (h - 1) - 1))
    gradient = np.linalg.lstsq(axes, np.clip(residual, -24, 24), rcond=None)[0]
    return gain.astype(np.float32), offset.astype(np.float32), np.clip(gradient, -20, 20).astype(np.float32)


def extract_reference_slide(rgb, quad):
    corners = screen_points(quad, rgb.shape)
    edges = np.linalg.norm(np.roll(corners, -1, axis=0) - corners, axis=1)
    width, height = round(max(edges[0], edges[2])), round(max(edges[1], edges[3]))
    if min(width, height) < 32 or width * height > MAX_PIXELS:
        raise ValueError("reference projection has an unsupported size")
    target = np.float32(rectangle_corners((0, 0, width - 1, height - 1)))
    matrix = cv2.getPerspectiveTransform(corners, target)
    return cv2.warpPerspective(rgb, matrix, (width, height),
                               flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def check_local_strokes(reference, target, valid):
    """Look for a small inconsistent passage on an otherwise matching slide."""
    # Match the softened projection before comparing letters. The original
    # reference stays sharp for rendering. Work on the bounded thumbnail.
    observed = cv2.GaussianBlur(target, (0, 0), 0.6) - cv2.GaussianBlur(target, (0, 0), 4)
    background = cv2.GaussianBlur(reference, (0, 0), 4)
    observed_values = observed[valid]

    def agreement(candidate):
        values = candidate[valid]
        return float(values @ observed_values) / max(float(np.linalg.norm(values)), 1e-6)

    candidates = (cv2.GaussianBlur(reference, (0, 0), sigma) - background
                  for sigma in (0.7, 1.4, 1.9, 2.35, 2.7, 3.2))
    matched = max(candidates, key=agreement)

    # Windowed correlation ignores brightness offsets and projector gain.
    # Keep the windows and the blur footprint clear of occlusions and edges.
    def mean(values):
        return cv2.blur(values, (17, 9))

    a, b = mean(matched), mean(observed)
    variance_a = mean(matched * matched) - a * a
    variance_b = mean(observed * observed) - b * b
    interior = cv2.erode(valid.astype(np.uint8), np.ones((21, 29), np.uint8),
                         borderType=cv2.BORDER_CONSTANT, borderValue=0)
    usable = (interior != 0) & (variance_a > 1) & (variance_b > 4)
    if np.count_nonzero(usable) < 64:
        return
    covariance = mean(matched * observed) - a * b
    correlation = covariance[usable] / np.sqrt(variance_a[usable] * variance_b[usable])
    median = np.median(correlation)
    # Changed numbers can occupy much less than 1% of the slide. Look for a
    # connected patch of disagreement, ignoring isolated compression artifacts.
    outliers = np.zeros(valid.shape, np.uint8)
    outliers[usable] = median - correlation > max(0.05, 5 * (1 - median))
    _, _, stats, _ = cv2.connectedComponentsWithStats(outliers)
    if np.any(stats[1:, cv2.CC_STAT_AREA] >= 48):
        raise ReferenceMismatch("local slide detail differs; check the wording, numbers and alignment")


def verify_reference_content(aligned, photographed, mask):
    """Compare interior stroke patterns before blending a sibling frame."""
    ref = thumbnail(aligned, 400)
    h, w = ref.shape[:2]
    raw = cv2.resize(photographed, (w, h), interpolation=cv2.INTER_AREA)
    valid = cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA) == 255
    valid = cv2.erode(valid.astype(np.uint8), np.ones((7, 7), np.uint8),
                      borderType=cv2.BORDER_CONSTANT, borderValue=0).astype(bool)
    reference, target = (cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) for rgb in (ref, raw))
    bands = []
    for gray in (reference, target):
        strokes = cv2.GaussianBlur(gray, (0, 0), 0.8) - cv2.GaussianBlur(gray, (0, 0), 3.0)
        bands.append(np.clip(strokes, -30, 30))
    x, y = (band[valid] for band in bands)
    denominator = np.linalg.norm(x) * np.linalg.norm(y)
    if len(x) < 64 or denominator <= 0 or np.std(y) < 1.5 or float(x @ y) / denominator < 0.43:
        raise ReferenceMismatch("reference slide does not match clearly enough; check both slide quadrilaterals")
    check_local_strokes(reference, target, valid)


def restore_slide(rgb, photographed, slide, quad, visible_screen, protected, strength, from_reference=False):
    corners = screen_points(quad, rgb.shape)
    if cv2.contourArea(corners) < 64:
        raise ValueError("slide projection is too small")
    height, width = rgb.shape[:2]
    left, top, box_w, box_h = cv2.boundingRect(corners)
    x, y = max(0, left), max(0, top)
    w, h = min(width, left + box_w) - x, min(height, top + box_h) - y
    if w < 3 or h < 3:
        raise ValueError("slide projection has no usable area inside the photo")
    slide_h, slide_w = slide.shape[:2]
    source = np.float32(rectangle_corners((0, 0, slide_w - 1, slide_h - 1)))
    matrix = cv2.getPerspectiveTransform(source, (corners - (x, y)).astype(np.float32))
    interpolation = cv2.INTER_LANCZOS4 if from_reference else cv2.INTER_LINEAR
    aligned = cv2.warpPerspective(slide, matrix, (w, h), flags=interpolation,
                                  borderMode=cv2.BORDER_REPLICATE)
    mask = screen_mask(corners, x, y, w, h)
    if visible_screen is not None:
        mask &= screen_mask(screen_points(visible_screen, rgb.shape), x, y, w, h)
    sample_mask = mask * 255
    for left, top, right, bottom in protected:
        lx, rx = max(0, left - x), min(w, right - x)
        ty, by = max(0, top - y), min(h, bottom - y)
        if lx < rx and ty < by:
            sample_mask[ty:by, lx:rx] = 0
    raw = photographed[y:y + h, x:x + w]
    if from_reference:
        verify_reference_content(aligned, raw, sample_mask)
    gain, offset, field = fit_slide_colors(aligned, raw, sample_mask)

    if from_reference:
        # A photographed reference already has the projector's softness.
        # Retain its local contrast while keeping the target's midtones.
        interior = thumbnail(aligned, 448)
        center = np.median(interior.reshape(-1, 3), axis=0)
        reference_gain = np.maximum(gain, 0.9)
        offset += center * (gain - reference_gain)
        gain = reference_gain
        finer_detail = cv2.GaussianBlur(aligned, (0, 0), 0.85)
    else:
        # Soften digital originals to the scale of the projection.
        softness = float(np.clip(min(w, h) / 580, 0.6, 1.65))
        aligned = cv2.GaussianBlur(aligned, (0, 0), softness)
    clearance = cv2.distanceTransform(np.pad(mask, 1), cv2.DIST_L2, 3)[1:-1, 1:-1]
    feather = max(5, round(min(w, h) * 0.035))
    horizontal = np.linspace(-1, 1, w, dtype=np.float32)[None, :, None]
    rows_per_block = max(1, 1_000_000 // w)
    for start in range(0, h, rows_per_block):
        stop = min(start + rows_per_block, h)
        vertical = (2 * np.arange(start, stop, dtype=np.float32) / (h - 1) - 1)[:, None, None]
        local = np.clip(field[0] + horizontal * field[1] + vertical * field[2], -24, 24)
        detail = aligned[start:stop].astype(np.float32)
        projected = detail * gain + offset + local
        if from_reference:
            projected += np.clip(0.55 * (detail - finer_detail[start:stop]), -13, 13)
        np.clip(projected, 0, 255, out=projected)
        amount = strength * screen_weight(clearance[start:stop], feather, x, y + start, protected)
        destination = rgb[y + start:y + stop, x:x + w]
        destination[:] = np.rint(destination + (projected - destination) * amount[..., None]).astype(np.uint8)


def correct(rgb, options, detector, batch_midpoint, slide=None, from_reference=False):
    angle = 0.0
    if options.no_straighten:
        rotation_reason = "automatic straightening was turned off"
    elif (options.screen or options.subject is not None or options.perspective is not None
          or slide is not None or options.protect or options.crop_focus is not None):
        rotation_reason = "skipped so marked regions keep their coordinates"
    else:
        angle, rotation_reason = straighten_angle(rgb)
        if angle:
            rgb, angle = rotate_crop(rgb, angle)
            if not angle:
                rotation_reason = "rotating would crop more than 7% of the frame"
    sample = thumbnail(rgb, 512)
    gray = cv2.cvtColor(sample, cv2.COLOR_RGB2GRAY)
    midpoint, highlight = np.percentile(gray, [50, 99]) / 255
    strength = float(np.clip((0.44 - midpoint) * 1.8, -0.18, 0.55))
    if batch_midpoint is not None:
        strength += float(np.clip((batch_midpoint - midpoint) * 1.1, -0.12, 0.12))
    strength += options.shadow_lift
    gains = np.ones(3, dtype=np.float32) if options.keep_color else neutral_gains(sample, gray)
    # A per-channel lookup avoids an extra full-size float RGB buffer.
    colors = np.clip(np.rint(np.arange(256)[:, None] * gains), 0, 255).astype(np.uint8)
    balanced = np.dstack([colors[rgb[:, :, c], c] for c in range(3)])
    channels = cv2.cvtColor(balanced, cv2.COLOR_RGB2YCrCb)
    luma = channels[:, :, 0].astype(np.float32) / 255
    subject_box = None if options.subject is None else region_pixels(options.subject, rgb.shape)
    if subject_box is not None:
        left, top, right, bottom = subject_box
        before_lift = luma[top:bottom, left:right].copy()
        subject_peak = balanced[top:bottom, left:right].max(axis=2).astype(np.float32) / 255
        cast_share = colored_light_share(balanced[top:bottom, left:right])
    if highlight < 0.36:
        strength *= 0.5
    luma += strength * luma * (1 - luma) ** 2
    faces = find_faces(rgb, detector) if detector is not None and options.subject is None else ()
    luma, lifted = lift_faces(luma, faces)
    cast_eased = 0.0
    if subject_box is not None:
        left, top, right, bottom = subject_box
        patch = luma[top:bottom, left:right]
        headroom = np.clip(HIGHLIGHT_CEILING - subject_peak, 0, None)
        lift_subject(luma, options.subject, options.subject_strength, subject_peak + patch - before_lift)
        # The whole-photo lift can also clip a colored channel, so hold the subject to its headroom.
        y = np.abs(np.linspace(-1, 1, patch.shape[0], dtype=np.float32))[:, None]
        x = np.abs(np.linspace(-1, 1, patch.shape[1], dtype=np.float32))
        inside = np.clip(16 * (1 - np.maximum(x, y)), 0, 1)
        patch -= inside * np.clip(patch - before_lift - headroom, 0, None)
    channels[:, :, 0] = np.clip(np.rint(luma * 255), 0, 255).astype(np.uint8)
    if subject_box is not None:
        cast_eased = ease_subject_cast(channels, options.subject, cast_share, options.subject_strength)
    if midpoint < 0.42:
        for channel in (1, 2):
            chroma = channels[:, :, channel]
            blurred = cv2.GaussianBlur(chroma, (5, 5), 0.9)
            channels[:, :, channel] = cv2.addWeighted(chroma, 0.65, blurred, 0.35, 0)
    corrected = cv2.cvtColor(channels, cv2.COLOR_YCrCb2RGB)
    checks = [("face", (x + w // 4, y + h // 4, x + 3 * w // 4, y + 3 * h // 4)) for x, y, w, h in faces]
    checks.extend(("preserve_face", region_pixels(region, rgb.shape)) for region in options.preserve_face)
    if subject_box is not None:
        checks.append(("subject", subject_box))
    height, width = rgb.shape[:2]
    clipping = [{
        "region": kind,
        "box_percent": [round(float(100 * value / size), 1)
                        for value, size in zip(box, (width, height, width, height))],
        "clipped_before_percent": clipped_percent(rgb, box),
        "clipped_after_percent": clipped_percent(corrected, box),
    } for kind, box in checks]
    details = {"rotation_reason": rotation_reason, "highlight_clipping": clipping,
               "subject_cast_eased": round(cast_eased, 3)}
    protected = [(x, y, x + w, y + h) for x, y, w, h in faces]
    protected.extend(region_pixels(region, rgb.shape)
                     for region in [*options.protect, *options.preserve_face])
    if subject_box is not None:
        protected.append(subject_box)
    glare_adjusted = False
    for outline, white in zip(options.screen, options.screen_white):
        if white is not None or options.screen_text or options.screen_glare:
            adjusted = adjust_screen(corrected, outline, white, options.screen_text,
                                     protected, options.screen_glare)
            glare_adjusted = glare_adjusted or adjusted
    if slide is not None:
        calibration = corrected if any(options.screen_white) or options.screen_glare else rgb
        visible_screen = options.screen[0] if options.screen else None
        restore_slide(corrected, calibration, slide, options.slide_quad, visible_screen, protected,
                      options.slide_strength, from_reference)
    applied_strength, stretch = None, None
    if options.perspective is not None:
        keep_points = []
        for outline in options.screen:
            keep_points.extend(np.asarray(outline).reshape(-1, 2))
        if options.subject is not None:
            keep_points.extend(rectangle_corners(options.subject))
        for region in options.protect:
            keep_points.extend(rectangle_corners(region))
        if slide is not None and not options.screen:
            quad = np.float32(options.slide_quad).reshape(4, 2)
            frame = np.float32(rectangle_corners((0, 0, 100, 100)))
            _, visible = cv2.intersectConvexConvex(quad, frame)
            if visible is not None:
                keep_points.extend(visible.reshape(-1, 2))
        corrected, applied_strength, stretch = correct_perspective(
            corrected, options.perspective, options.perspective_strength, keep_points, options.preserve_face)
    return corrected, angle, lifted, glare_adjusted, applied_strength, stretch, details


def crop_window(width, height, ratio, focus=None, keep=None):
    """Return (left, top, right, bottom), whether focus fits, and whether keep was included."""
    full_w = min(width, height * ratio)
    full_h = full_w / ratio
    if focus is None:
        left, top = (width - full_w) / 2, (height - full_h) / 2
        return (round(left), round(top), round(left + full_w), round(top + full_h)), True, None

    def spans(box):
        x0, y0, x1, y1 = box
        return (x0 * width / 100, x1 * width / 100), (y0 * height / 100, y1 * height / 100)

    def padded(span, limit):
        margin = CROP_MARGIN * (span[1] - span[0])
        return max(0.0, span[0] - margin), min(float(limit), span[1] + margin)

    def size_for(need_x, need_y):
        return min(full_w, max(need_x[1] - need_x[0], (need_y[1] - need_y[0]) * ratio))

    focus_x, focus_y = spans(focus)
    need_x, need_y = padded(focus_x, width), padded(focus_y, height)
    focus_fits = need_x[1] - need_x[0] <= full_w and need_y[1] - need_y[0] <= full_h
    keep_included = None
    if keep is not None:
        keep_x, keep_y = spans(keep)
        both_x = padded((min(focus_x[0], keep_x[0]), max(focus_x[1], keep_x[1])), width)
        both_y = padded((min(focus_y[0], keep_y[0]), max(focus_y[1], keep_y[1])), height)
        crop_w = size_for(both_x, both_y)
        # Keep the extra region only while the people still fill at least half the frame one way.
        keep_included = (both_x[1] - both_x[0] <= full_w and both_y[1] - both_y[0] <= full_h
                         and max((focus_x[1] - focus_x[0]) / crop_w,
                                 (focus_y[1] - focus_y[0]) * ratio / crop_w) >= 0.5)
        if keep_included:
            need_x, need_y = both_x, both_y
    crop_w = size_for(need_x, need_y)
    crop_h = crop_w / ratio

    def place(center, need, size, limit):
        start = center - size / 2
        if need[1] - need[0] <= size:
            start = min(max(start, need[1] - size), need[0])
        return min(max(start, 0), limit - size)

    left = place(sum(focus_x) / 2, need_x, crop_w, width)
    top = place(sum(focus_y) / 2, need_y, crop_h, height)
    return (round(left), round(top), round(left + crop_w), round(top + crop_h)), focus_fits, keep_included


def save_crops(folder, source, rgb, options):
    """Save the fixed channel crops of one corrected photo and describe each one."""
    entries = []
    height, width = rgb.shape[:2]
    for name, ratio, target, use in CROPS:
        box, focus_fits, keep_fits = crop_window(width, height, ratio, options.crop_focus, options.crop_keep)
        left, top, right, bottom = box
        piece = rgb[top:bottom, left:right]
        entry = {"name": name, "use": use, "box_pixels": list(box)}
        warnings = []
        if target is not None:
            scale = target[0] / piece.shape[1]
            if scale <= MAX_CROP_UPSCALE:
                method = cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4
                piece = cv2.resize(piece, target, interpolation=method)
                entry["scale"] = round(scale, 3)
            else:
                warnings.append(f"kept at {piece.shape[1]}x{piece.shape[0]}: the {target[0]}x{target[1]} "
                                f"delivery size would need a {scale:.2f}x enlargement")
        entry["size"] = [int(piece.shape[1]), int(piece.shape[0])]
        if options.crop_focus is None:
            warnings.append("centered crop: no crop_focus was given, so check that nobody is cut")
        elif not focus_fits:
            warnings.append("crop_focus does not fit this shape and is cut")
        if keep_fits is not None:
            entry["keep_included"] = bool(keep_fits)
            if not keep_fits:
                warnings.append("crop_keep was left out: including it would cut crop_focus or shrink "
                                "the people below half the frame")
        if warnings:
            entry["warnings"] = warnings
        path = folder / f"{source.stem}_{name}{source.suffix}"
        if path.exists():
            entry.update(status="skipped", reason=f"output already exists: {path}")
        else:
            save_photo(path, np.ascontiguousarray(piece))
            entry.update(status="saved", file=str(path))
        entries.append(entry)
    return entries


def write_pick_list(path, results):
    """List every delivered file with its use, size, and composite status."""
    lines = ["# Pick list", "",
             "Review each crop before posting. Label composites in captions for documentary use.", "",
             "| File | Use | Size | Composite | Check |", "| --- | --- | --- | --- | --- |"]
    for result in results:
        if result["status"] != "saved":
            continue
        composite = result.get("source_edit", "no")
        checks = []
        if "highlight_warning" in result:
            checks.append(result["highlight_warning"])
        if "reference_rejected" in result:
            checks.append("Slide kept for review: " + result["reference_rejected"])
        if "reference_warning" in result:
            checks.append(result["reference_warning"])
        lines.append(f"| {Path(result['output']).name} | Corrected master | | {composite} | {'; '.join(checks)} |")
        for crop in result.get("crops", ()):
            if crop["status"] != "saved":
                continue
            width, height = crop["size"]
            lines.append(f"| crops/{Path(crop['file']).name} | {crop['use']} | {width}x{height} | {composite} | "
                         f"{'; '.join([*checks, *crop.get('warnings', ())])} |")
    try:
        with open(path, "x", encoding="utf-8", opener=open_regular_file) as file:
            file.write("\n".join(lines) + "\n")
    except FileExistsError:
        print(f"Pick list already exists and was left unchanged: {path}", file=sys.stderr)


def save_photo(path, rgb):
    file_format = FORMATS[path.suffix.lower()]
    data = io.BytesIO()
    Image.fromarray(rgb).save(data, format=file_format, icc_profile=SRGB.tobytes(),
                             **SAVE_OPTIONS.get(file_format, {}))
    destination = open(path, "xb", opener=open_regular_file)
    try:
        with destination:
            destination.write(data.getbuffer())
    except OSError:
        path.unlink(missing_ok=True)
        raise


def validate_quad(quad, label, limits):
    corners = np.asarray(quad, dtype=np.float32).reshape(4, 2)
    tl, tr, br, bl = corners
    lower, upper = limits
    if (not ((corners >= lower) & (corners <= upper)).all()
            or not cv2.isContourConvex(corners)
            or not (tl[0] < tr[0] and bl[0] < br[0] and tl[1] < bl[1] and tr[1] < br[1])):
        raise ValueError(f"{label} needs top-left, top-right, bottom-right, bottom-left corners")


def validate_options(parser, args, from_reference=False):
    for label, regions in (("--screen", args.screen), ("--screen-white", args.screen_white),
                           ("--protect", args.protect), ("--preserve-face", args.preserve_face)):
        if len(regions) > MAX_REPEATED_REGIONS:
            parser.error(f"{label} accepts at most {MAX_REPEATED_REGIONS} regions per photo")
    if not 0 <= args.shadow_lift <= 1:
        parser.error("--shadow-lift must be between 0 and 1")
    if not 0 < args.perspective_strength <= 1:
        parser.error("--perspective-strength must be above 0 and at most 1")
    has_slide = args.slide is not None or from_reference
    if has_slide != (args.slide_quad is not None):
        parser.error("--slide and --slide-quad are required together")
    if args.slide_strength is not None and not has_slide:
        parser.error("--slide-strength requires --slide")
    if args.slide_strength is None:
        args.slide_strength = 0.78
    if not 0 < args.slide_strength <= 1:
        parser.error("--slide-strength must be above 0 and at most 1")
    if args.slide is not None and args.slide.suffix.lower() not in FORMATS:
        parser.error("--slide must be a JPEG, PNG, or WebP image")

    for label, quad in (("--perspective", args.perspective), ("--slide-quad", args.slide_quad)):
        if quad is not None:
            limits = (-50, 150) if label == "--slide-quad" else (0, 100)
            try:
                validate_quad(quad, label, limits)
            except ValueError as error:
                parser.error(str(error))

    if args.subject_strength is not None and args.subject is None:
        parser.error("--subject-strength requires --subject")
    if args.subject_strength is None:
        args.subject_strength = 1.0
    if not 0 <= args.subject_strength <= 1.5:
        parser.error("--subject-strength must be between 0 and 1.5")
    if not args.screen and (args.screen_white or args.screen_text is not None or args.screen_glare):
        parser.error("screen color, text, and glare options require a --screen outline")
    if args.screen_white and len(args.screen_white) != len(args.screen):
        parser.error("give one --screen-white sample per --screen, in the same order, or omit them all")
    if has_slide and len(args.screen) > 1:
        parser.error("--slide supports at most one --screen outline")
    if not 0 <= args.screen_glare <= 1:
        parser.error("--screen-glare must be between 0 and 1")
    if args.protect and not args.screen and not has_slide and args.perspective is None:
        parser.error("--protect requires screen, slide, or perspective correction")
    if args.preserve_face and args.perspective is None:
        parser.error("--preserve-face requires --perspective")
    if args.screen_text is None:
        args.screen_text = 0.55 if args.screen and not has_slide else 0.0
    if not 0 <= args.screen_text <= 1:
        parser.error("--screen-text must be between 0 and 1")
    if args.crop_keep is not None and args.crop_focus is None:
        parser.error("--crop-keep requires --crop-focus")
    if args.crop_focus is not None and args.perspective is not None:
        parser.error("--crop-focus cannot be combined with --perspective; crop the corrected photo in a second run")
    if args.crop_focus is not None:
        args.crops = True
    regions = [("--subject", args.subject), ("--crop-focus", args.crop_focus), ("--crop-keep", args.crop_keep)]
    regions.extend(("--screen-white", rectangle) for rectangle in args.screen_white)
    regions.extend(("--protect", rectangle) for rectangle in args.protect)
    regions.extend(("--preserve-face", rectangle) for rectangle in args.preserve_face)
    for label, region in regions:
        if region is not None:
            x0, y0, x1, y1 = region
            if not (0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100):
                parser.error(f"{label} must be an ordered rectangle inside the photo")
    if not args.screen_white:
        args.screen_white = [None] * len(args.screen)
    for outline, white in zip(args.screen, args.screen_white):
        if len(outline) not in range(8, 25, 2):
            parser.error("--screen must contain 4–12 pairs of coordinates")
        corners = np.asarray(outline, dtype=np.float32).reshape(-1, 2)
        if not ((corners >= 0) & (corners <= 100)).all():
            parser.error("--screen vertices must be inside the photo")
        if len(np.unique(corners, axis=0)) != len(corners) or outline_has_crossings(corners) or not cv2.contourArea(corners):
            parser.error("--screen must be an ordered outline with no repeated vertices or crossings")
        if white is not None and any(cv2.pointPolygonTest(corners, point, False) < 0
                                     for point in rectangle_corners(white)):
            parser.error("--screen-white must be inside --screen")


def numeric_values(values, length=None):
    return (isinstance(values, list) and (length is None or len(values) == length)
            and all(type(number) in (int, float) and -1e6 < number < 1e6 for number in values))


def read_event_plan(path, originals):
    if path.is_symlink():
        raise ValueError("event plan must not be a symbolic link")
    with open(path, "rb", opener=open_regular_file) as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PLAN_BYTES:
            raise ValueError("event plan must be a regular JSON file up to 1 MiB")
        data = file.read(MAX_PLAN_BYTES + 1)
        if len(data) > MAX_PLAN_BYTES:
            raise ValueError("event plan exceeds 1 MiB")
    plan = json.loads(data, object_pairs_hook=unique_plan_object)
    if not isinstance(plan, dict) or not plan.keys() <= originals.keys():
        raise ValueError("event plan keys must be names of photos in the input folder")
    return plan


def event_job(base, filename, recipe, originals):
    if not isinstance(recipe, dict):
        raise ValueError("photo settings must be a JSON object")
    flags = {"keep_color", "no_faces", "no_straighten", "crops"}
    amounts = {"shadow_lift", "subject_strength", "screen_text", "screen_glare", "perspective_strength"}
    regions = {"subject": 4, "perspective": 8, "crop_focus": 4, "crop_keep": 4}
    repeated = {"protect": 4, "screen_white": 4, "preserve_face": 4, "screen": None}
    job = copy(base)
    for name, value in recipe.items():
        if name == "reference":
            continue
        valid = ((name in flags and type(value) is bool)
                 or (name in amounts and numeric_values([value], 1))
                 or (name in regions and numeric_values(value, regions[name]))
                 or (name in repeated and isinstance(value, list) and
                     all(numeric_values(points, repeated[name]) for points in value)))
        if not valid:
            raise ValueError(f"unsupported option or value: {name}")
        setattr(job, name, value)
    reference = recipe.get("reference")
    if "reference" not in recipe:
        return job, None
    if (not isinstance(reference, dict)
            or not {"photo", "quad", "target_quad"} <= reference.keys()
            or not reference.keys() <= {"photo", "quad", "target_quad", "strength", "text_check"}
            or not isinstance(reference["photo"], str)
            or reference["photo"] not in originals or reference["photo"] == filename
            or not numeric_values(reference["quad"], 8) or not numeric_values(reference["target_quad"], 8)
            or not numeric_values([reference.get("strength", 0.78)], 1)):
        raise ValueError("reference requires a different original photo from this folder and two quadrilaterals")
    validate_quad(reference["quad"], "reference.quad", (0, 100))
    if "text_check" in reference:
        validate_text_check(reference["text_check"])
    job.slide_quad = reference["target_quad"]
    job.slide_strength = reference.get("strength", 0.78)
    return job, (originals[reference["photo"]], reference["quad"], reference.get("text_check"))


def discover_references(paths, reports):
    """Compare visible originals within one folder. Never break a tie by filename."""
    if len(paths) > MAX_SCAN_PHOTOS:
        for report in reports.values():
            report["reference_warning"] = f"Over {MAX_SCAN_PHOTOS} photos. Split the event or use --event-plan."
        return {}
    screens, digests = {}, {}
    for path in paths:
        try:
            photo, digest = open_photo(path, with_digest=True)
            screens[path] = event_match.describe(photo)
            digests[path] = digest
            del photo
        except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError, cv2.error):
            reports[path]["reference_warning"] = "Could not inspect this photo for slide matches."
    matches = {}
    for target, view in screens.items():
        if not view:
            continue
        candidates = []
        for path, other in screens.items():
            if path == target or not other or digests[path] == digests[target]:
                continue
            match = event_match.match(view, other)
            if match:
                candidates.append((path, match))
        report = reports[target]
        if len(candidates) > 1:
            report["reference_candidates"] = [path.name for path, _ in candidates]
            report["reference_rejected"] = "multiple close-ups match; select the right page with --event-plan"
        elif candidates:
            path, match = candidates[0]
            report["reference_candidate"] = {
                "photo": path.name, "photo_sha256": digests[path],
                "target_sha256": digests[target],
                "quad": match["quad"], "target_quad": match["target_quad"],
            }
            matches[target] = (path, match["quad"], None)
    return matches


def vision_lines(slide):
    """Only pass a bounded projection to the bundled reader, never the agenda or paths."""
    helper = Path(__file__).resolve().with_name("slide_ocr.swift")
    if (sys.platform != "darwin" or helper.is_symlink() or not helper.is_file()
            or not Path("/usr/bin/swift").is_file()):
        return None
    try:
        if subprocess.run(["/usr/bin/xcode-select", "-p"], cwd=helper.parent, timeout=5,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            return None
        data = io.BytesIO()
        Image.fromarray(thumbnail(slide, 2000)).save(data, format="PNG")
        result = subprocess.run(["/usr/bin/swift", str(helper)], cwd=helper.parent,
                                input=data.getvalue(), capture_output=True, timeout=90, check=True)
        lines = json.loads(result.stdout)
        if isinstance(lines, list) and len(lines) >= 2 and all(isinstance(s, str) and s.strip() for s in lines):
            return lines
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def checked_slide(reference, files, report, use_ocr):
    """Share the document policy across inferred pairs and explicitly planned pairs."""
    source, corners, check = reference
    report["reference_photo"] = source.name
    files.preflight(report)
    candidate = report.get("reference_candidate")
    if candidate:
        if not files.documents:
            raise ReferenceMismatch("automatic matches need an event document; verify the page before blending")
        digest = candidate["photo_sha256"]
        reviewed = files.transcript(digest)
        if reviewed:
            check, report["reference_transcript"] = reviewed
        elif files.transcripts:
            raise ReferenceMismatch("no reviewed transcript matches the close-up hash")
    else:
        digest = check["photo_sha256"] if check else None
    try:
        slide = extract_reference_slide(open_photo(source, digest), corners)
    except ReferenceMismatch:
        raise
    except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError, cv2.error) as error:
        raise ReferenceMismatch("cannot read the reference slide") from error
    if candidate and not check and use_ocr:
        lines = vision_lines(slide)
        if lines:
            check = {"lines": lines, "photo_sha256": digest}
            report["reference_transcript"] = "macOS Vision"
    if check or files.documents:
        files.verify(check, report)
    return slide


def should_find_faces(options):
    return not options.no_faces and options.subject is None and not options.preserve_face


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("inputs", type=Path, nargs="+", help="photo files or flat folders")
    parser.add_argument("--output", type=Path, required=True, help="separate output folder")
    parser.add_argument("--match-exposure", action="store_true",
                        help="gently match exposure within photos with comparable lighting")
    parser.add_argument("--event-plan", type=Path,
                        help="one folder: JSON mapping photo names to settings and optional sibling references")
    parser.add_argument("--no-auto-reference", action="store_true",
                        help="use a plain batch pass without finding sibling slide references")
    parser.add_argument("--no-ocr", action="store_true",
                        help="skip local macOS Vision, still use reviewed photo transcripts")
    parser.add_argument("--keep-color", action="store_true", help="skip white-balance adjustment")
    parser.add_argument("--no-straighten", action="store_true", help="skip automatic rotation and crop")
    parser.add_argument("--no-faces", action="store_true", help="skip local face lightening")
    parser.add_argument("--shadow-lift", type=float, default=0.0, metavar="AMOUNT",
                        help="extra whole-photo shadow lift from 0 to 1")
    parser.add_argument("--subject", type=float, nargs=4, metavar="PCT",
                        help="one photo: subject rectangle x0 y0 x1 y1 in 0–100 percent")
    parser.add_argument("--subject-strength", type=float, metavar="AMOUNT",
                        help="local subject lift multiplier from 0 to 1.5 (default: 1)")
    parser.add_argument("--protect", type=float, nargs=4, metavar="PCT", action="append", default=[],
                        help="repeatable rectangle to keep out of screen edits and inside perspective crops")
    parser.add_argument("--screen", type=float, nargs="+", metavar="PCT", action="append", default=[],
                        help="repeatable: 4–12 points around a visible screen, x y pairs in 0–100 percent")
    parser.add_argument("--screen-white", type=float, nargs=4, metavar="PCT", action="append", default=[],
                        help="one neutral sample rectangle per marked screen, in screen order")
    parser.add_argument("--screen-text", type=float, metavar="AMOUNT",
                        help="screen-only text contrast from 0 to 1 (default with --screen: 0.55)")
    parser.add_argument("--screen-glare", type=float, default=0.0, metavar="AMOUNT",
                        help="expand remaining detail near white inside the screen (0–1)")
    parser.add_argument("--slide", type=Path, help="original slide image for a source-based restoration")
    parser.add_argument("--slide-quad", type=float, nargs=8, metavar="PCT",
                        help="projected slide corners clockwise from top left, including edges outside the frame")
    parser.add_argument("--slide-strength", type=float, metavar="AMOUNT",
                        help="blend strength above 0 and up to 1 (default 0.78)")
    parser.add_argument("--perspective", type=float, nargs=8, metavar="PCT",
                        help="one photo: flat rectangle corners in x y percent, starting at top left")
    parser.add_argument("--perspective-strength", type=float, default=0.65, metavar="AMOUNT",
                        help="perspective correction amount above 0 and up to 1 (default 0.65)")
    parser.add_argument("--preserve-face", type=float, nargs=4, metavar="PCT", action="append", default=[],
                        help="repeatable face box: limit perspective stretch and skip automatic face brightening")
    parser.add_argument("--crops", action="store_true",
                        help="also save press, portrait, square, and link crops plus a pick list")
    parser.add_argument("--crop-focus", type=float, nargs=4, metavar="PCT",
                        help="one photo: rectangle around the people every crop must keep whole")
    parser.add_argument("--crop-keep", type=float, nargs=4, metavar="PCT",
                        help="one photo: rectangle to include in a crop when it fits, such as a sign")
    args = parser.parse_args()

    version = re.fullmatch(r"(\d+)\.\d+\.\d+(?:\.post\d+)?", pillow_version)
    if version is None or int(version[1]) < 13:
        parser.error(
            f"Pillow {pillow_version} is installed. Safe EXIF parsing requires Pillow 13.0.0 "
            "or newer stable. Follow the README quick start to install the pinned packages."
        )
    if args.no_auto_reference and args.event_plan is not None:
        parser.error("--no-auto-reference cannot be combined with --event-plan")
    if args.event_plan is None:
        validate_options(parser, args)
    else:
        if len(args.inputs) != 1 or not args.inputs[0].is_dir():
            parser.error("--event-plan needs one input folder")
        per_photo = ("subject", "subject_strength", "screen_text", "slide", "slide_quad", "slide_strength",
                     "perspective", "crop_focus", "crop_keep")
        if (any(getattr(args, key) is not None for key in per_photo)
                or any((args.protect, args.screen, args.screen_white, args.screen_glare, args.preserve_face))
                or args.perspective_strength != 0.65):
            parser.error("put per-photo settings in the event plan")
    paths = {}
    for entry in args.inputs:
        if entry.is_symlink():
            parser.error("input must not be a symbolic link")
        if not entry.exists():
            parser.error(f"input does not exist: {entry}")
        candidates = sorted(entry.iterdir()) if entry.is_dir() else [entry]
        for path in candidates:
            if entry.is_dir() and path.name.startswith("."):
                continue
            if not path.is_symlink() and path.is_file() and path.suffix.lower() in FORMATS:
                paths.setdefault(path.resolve(), path)
            elif not entry.is_dir():
                parser.error(f"unsupported input: {path}")
    if not paths:
        parser.error("no JPEG, PNG, or WebP files found")
    if len(paths) != 1 and (args.screen or any(
            region is not None for region in (args.subject, args.perspective, args.slide, args.crop_focus))):
        parser.error("region options and slide restoration apply to one input photo at a time")
    if args.output.is_symlink():
        parser.error("output directory must not be a symbolic link")
    output = args.output.resolve()
    source_folders = {path.parent for path in paths}
    source_folders.update(path.parent.resolve() for path in paths.values())
    if output in source_folders:
        parser.error("output must be separate from every input folder")
    names = [normalize("NFC", path.name.casefold()) for path in paths.values()]
    if len(names) != len(set(names)):
        parser.error("multiple inputs have the same filename; run each folder separately")
    jobs = {path: (args, None) for path in paths.values()}
    if args.event_plan is not None:
        originals = {path.name: path for path in paths.values()}
        try:
            plan = read_event_plan(args.event_plan, originals)
        except (OSError, ValueError, RecursionError) as error:
            parser.error(f"event plan: {error}")
        for path in paths.values():
            try:
                job, reference = event_job(args, path.name, plan.get(path.name, {}), originals)
            except ValueError as error:
                parser.error(f"event plan for {path.name}: {error}")
            validate_options(parser, job, from_reference=reference is not None)
            jobs[path] = job, reference
    reports = {path: {} for path in paths.values()}
    if (args.event_plan is None and not args.no_auto_reference and len(args.inputs) == 1
            and args.inputs[0].is_dir() and len(paths) > 1):
        for path, reference in discover_references(paths.values(), reports).items():
            job = copy(args)
            job.slide_quad = reports[path]["reference_candidate"]["target_quad"]
            jobs[path] = job, reference
    evidence = EventFiles(args.inputs[0]) if any(ref for _, ref in jobs.values()) else None
    try:
        output.mkdir(mode=0o700, parents=True, exist_ok=True)
    except OSError as error:
        parser.error(f"cannot create the output folder: {error}")

    detector = None
    if any(should_find_faces(options) for options, _ in jobs.values()):
        detector = load_face_detector()
        if detector is None:
            print("Local face lightening unavailable. Other corrections will run. "
                  "Run scripts/setup_env.py to repair the project dependencies.",
                  file=sys.stderr)

    midpoint = None
    unreadable = {}
    if args.match_exposure and len(paths) > 1:
        midpoints = []
        for path in paths.values():
            try:
                gray = cv2.cvtColor(thumbnail(open_photo(path), 512), cv2.COLOR_RGB2GRAY)
                midpoints.append(float(np.median(gray)) / 255)
            except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError, cv2.error) as error:
                unreadable[path] = str(error)
        if midpoints:
            midpoint = float(np.median(midpoints))

    results = []
    for path, (options, reference) in jobs.items():
        result = {"file": str(path), **reports[path]}
        destination = output / path.name
        try:
            if destination.exists():
                raise FileExistsError(f"output already exists: {destination}")
            if path in unreadable:
                raise ValueError(unreadable[path])
            slide = open_photo(options.slide) if options.slide is not None else None
            local_detector = detector if should_find_faces(options) else None
            candidate = result.get("reference_candidate")
            if candidate:
                original, digest = open_photo(path, with_digest=True)
            else:
                original = open_photo(path)
            try:
                if candidate and digest != candidate["target_sha256"]:
                    raise ReferenceMismatch("target changed since discovery; review the new photo")
                if reference is not None:
                    slide = checked_slide(reference, evidence, result, not args.no_ocr)
                correction = correct(original, options, local_detector, midpoint, slide,
                                     from_reference=reference is not None)
            except ReferenceMismatch as error:
                result["reference_rejected"] = str(error)
                slide = None
                correction = correct(original, options, local_detector, midpoint)
            fixed, angle, lifted, glare_adjusted, applied_strength, stretch, details = correction
            save_photo(destination, fixed)
            result.update(status="saved", output=str(destination),
                          rotation_degrees=round(angle, 2), rotation_reason=details["rotation_reason"],
                          faces_lightened=lifted,
                          subject_adjusted=options.subject is not None,
                          screen_balanced=any(options.screen_white),
                          screen_text_enhanced=bool(options.screen_text),
                          screen_glare_adjusted=glare_adjusted,
                          slide_restored=slide is not None,
                          perspective_corrected=options.perspective is not None)
            if options.crops:
                crops_folder = output / "crops"
                crops_folder.mkdir(mode=0o700, exist_ok=True)
                result["crops"] = save_crops(crops_folder, destination, fixed, options)
            if details["highlight_clipping"]:
                result["highlight_clipping"] = details["highlight_clipping"]
                if any(entry["clipped_after_percent"] > entry["clipped_before_percent"] + 1
                       for entry in details["highlight_clipping"]):
                    result["highlight_warning"] = "a face or subject has more clipped highlights than the original"
            if details["subject_cast_eased"]:
                result["subject_cast_eased"] = details["subject_cast_eased"]
            if reference is not None and slide is not None:
                result["source_edit"] = "same-event slide composite"
                if "reference_document" not in result:
                    result["reference_warning"] = "Visual match only. Check wording and numbers before posting."
            elif slide is not None:
                result["source_edit"] = "original slide composite"
                result["source_slide"] = options.slide.name
            if applied_strength is not None and stretch is not None:
                result["perspective_strength_applied"] = round(applied_strength, 4)
                result["face_stretch_percent"] = round(stretch * 100, 2)
        except FileExistsError as error:
            result.update(status="skipped", reason=str(error))
        except (OSError, ValueError, Image.DecompressionBombError, ImageCms.PyCMSError, cv2.error) as error:
            result.update(status="failed", reason=str(error))
        results.append(result)
    if any("crops" in result for result in results):
        write_pick_list(output / "picklist.md", results)
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return int(any(result["status"] == "failed" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
