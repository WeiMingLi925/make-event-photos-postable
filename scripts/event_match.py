"""Conservative, filename-independent suggestions for pairs of projected slides.

Each descriptor stores small rectified image patches. Before compositing,
the caller still checks the slide text, source bytes and stroke patterns.
"""

from dataclasses import dataclass

import cv2
import numpy as np


MAX_SIDE = 1024
MAX_SCREENS = 4
PATCH_SIZE = (160, 96)
PATCH_CORNERS = np.float32(((0, 0), (1, 0), (1, 1), (0, 1))) * np.float32(
    (PATCH_SIZE[0] - 1, PATCH_SIZE[1] - 1))
MARGIN = 7


@dataclass
class _Screen:
    corners: np.ndarray
    area: float
    aspect: float
    gray: np.ndarray
    detail: np.ndarray
    sharpness: float


def _masks(rgb):
    # Some projectors differ from the wall mostly in color, not luminance.
    smooth = cv2.GaussianBlur(rgb, (5, 5), 1.1)
    light, red, blue = cv2.split(cv2.cvtColor(smooth, cv2.COLOR_RGB2YCrCb))
    k = 2 * int(np.clip(round(min(light.shape) / 160), 1, 5)) + 1
    kernel = np.ones((k, k), np.uint8)
    for level in (90, 128, 166, 204, 232):
        yield cv2.morphologyEx(cv2.compare(light, level, cv2.CMP_GT), cv2.MORPH_OPEN, kernel)
    for plane in (red, blue):
        for tint in (plane >= 136, plane <= 120):
            yield cv2.morphologyEx(np.uint8(tint & (light > 100)), cv2.MORPH_OPEN, kernel)
    # An outline may survive on dark or multicolored slides.
    yield cv2.morphologyEx(cv2.Canny(light, 40, 110), cv2.MORPH_CLOSE, kernel)


def _ordered(points):
    tl, tr, br, bl = points
    return (cv2.isContourConvex(points) and tl[0] < tr[0] and bl[0] < br[0]
            and tl[1] < bl[1] and tr[1] < br[1])


def _screens(rgb):
    for mask in _masks(rgb):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if not 0.015 * mask.size < area < 0.93 * mask.size:
                continue
            hull = cv2.convexHull(contour)
            if area < 0.82 * cv2.contourArea(hull):
                continue
            points = cv2.approxPolyDP(hull, 0.025 * cv2.arcLength(hull, True), True).reshape(-1, 2)
            if len(points) != 4:
                continue
            points = np.roll(points, -np.argmin(points.sum(axis=1)), axis=0)
            if (not _ordered(points) or np.any(points < 2)
                    or np.any(points >= np.array(mask.shape[::-1]) - 2)):
                continue
            edges = np.linalg.norm(points - np.roll(points, -1, axis=0), axis=1)
            aspect = (edges[0] + edges[2]) / (edges[1] + edges[3])
            if min(edges) >= 48 and 1.05 <= aspect <= 2.45:
                yield points, area, aspect


def _normalize(values):
    centered = values - values.mean()
    return centered / max(np.linalg.norm(centered), 1e-6)


def describe(rgb):
    """Return bounded screen descriptors for one decoded, oriented RGB image."""
    height, width = rgb.shape[:2]
    if min(height, width) < 48:
        return []
    if max(height, width) > MAX_SIDE:
        scale = MAX_SIDE / max(height, width)
        size = (round(width * scale), round(height * scale))
        if min(size) < 48:
            return []
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bounds = np.array(gray.shape[::-1]) - 1
    screens = []
    for points, area, aspect in sorted(_screens(rgb), key=lambda c: -c[1]):
        corners = np.float32(points / bounds * 100)
        if any(np.max(abs(screen.corners - corners)) < 1 for screen in screens):
            continue
        matrix = cv2.getPerspectiveTransform(np.float32(points), PATCH_CORNERS)
        patch = cv2.warpPerspective(gray, matrix, PATCH_SIZE).astype(np.float32)
        interior = np.s_[MARGIN:-MARGIN, MARGIN:-MARGIN]
        light = cv2.GaussianBlur(patch, (0, 0), 0.8)[interior]
        detail = light - cv2.GaussianBlur(patch, (0, 0), 3.5)[interior]
        light_std, detail_std = light.std(), detail.std()
        if light_std < 3 or detail_std < 1 or np.mean(abs(detail) > 4) < 0.025:
            continue
        # Relative band energy discounts differences in exposure and contrast.
        screens.append(_Screen(corners, area * width * height / gray.size, aspect,
                               _normalize(light), _normalize(detail), detail_std / light_std))
        if len(screens) >= MAX_SCREENS:
            break
    return screens


def _candidates(target, reference):
    for dst in target:
        for src in reference:
            # Favor an actual close-up with additional detail, not another
            # distant frame, the reverse mapping or a resized duplicate.
            if src.area < 1.4 * dst.area or src.sharpness < 1.05 * dst.sharpness:
                continue
            if not 0.70 < src.aspect / dst.aspect < 1.45:
                continue
            layout = float(np.sum(dst.gray * src.gray))
            strokes = float(np.sum(dst.detail * src.detail))
            if layout > 0.65 and strokes > 0.25:
                yield layout + strokes, dst, src


def match(target, reference):
    """Return matching percentage quads and a similarity score, or None."""
    best = max(_candidates(target, reference), key=lambda item: item[0], default=None)
    if best is None:
        return None
    _, dst, src = best
    # Refine the best coarse correspondence once. ECC maps points in the
    # rectified target interior to the corresponding reference interior.
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 45, 1e-6)
    try:
        score, transform = cv2.findTransformECC(dst.gray, src.gray, np.eye(3, dtype=np.float32),
                                               cv2.MOTION_HOMOGRAPHY, criteria, None, 5)
    except cv2.error:  # Non-convergence is common on unrelated or weak images.
        return None
    if not np.isfinite(score) or score < 0.88:
        return None
    bounds = PATCH_CORNERS - MARGIN
    refined = cv2.perspectiveTransform(bounds[None], transform)[0]
    if not np.all(np.isfinite(refined)) or np.max(abs(refined - bounds)) > 12:
        return None
    source = cv2.getPerspectiveTransform(bounds, src.corners)
    corners = cv2.perspectiveTransform(refined[None], source)[0]
    if not _ordered(corners) or not np.all((corners >= 0) & (corners <= 100)):
        return None
    return {"quad": corners.ravel().tolist(), "target_quad": dst.corners.ravel().tolist(),
            "score": float(score)}
