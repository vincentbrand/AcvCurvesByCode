"""
The extraction of the curves from the acv files are from here:

  https://github.com/vbalnt/filterizer
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np
from PIL import Image
from scipy import interpolate


Point = Tuple[int, int]
Curve = List[Point]


@dataclass
class RandFilter:
    """Random RGB + composite curve filter (Lagrange interpolation)."""

    curves: List[Curve]
    polynomials: List[object]  # scipy returns a numpy.poly1d-like callable

    def __init__(self) -> None:
        self.curves = self._read_curves()
        self.polynomials = self._find_coefficients()

    @staticmethod
    def _random_curve(nr_curves: int) -> List[Curve]:
        curves: List[Curve] = []
        for _ in range(nr_curves - 1):
            curve: Curve = [(0, 0)]

            # Exclude 0 and 255 (same as original). random.sample gives unique ints.
            x = np.sort(random.sample(range(1, 255), 32))
            y = np.sort(random.sample(range(1, 255), 32))

            # Original code uses only the first two samples.
            curve.append((int(x[0]), int(y[0])))
            curve.append((int(x[1]), int(y[1])))
            curve.append((255, 255))
            curves.append(curve)

        # Last curve is a dummy placeholder (kept for identical indexing/behavior).
        curves.append([(255, 255)])
        return curves

    def _read_curves(self) -> List[Curve]:
        nr_curves = 5
        return self._random_curve(nr_curves)

    def _find_coefficients(self) -> List[object]:
        polynomials: List[object] = []
        for curve in self.curves:
            xdata = [pt[0] for pt in curve]
            ydata = [pt[1] for pt in curve]
            p = interpolate.lagrange(xdata, ydata)
            polynomials.append(p)
        return polynomials

    def get_r(self):
        return self.polynomials[1]

    def get_g(self):
        return self.polynomials[2]

    def get_b(self):
        return self.polynomials[3]

    def get_c(self):
        return self.polynomials[0]


class FilterManager:
    def __init__(self) -> None:
        self.filter_obj: RandFilter | None = None

    def set_filter(self, filter_obj: RandFilter) -> None:
        # Overwrites if such a filter already exists (same behavior as original).
        self.filter_obj = filter_obj

    def apply_filter(self, image_array: np.ndarray) -> np.ndarray:
        if self.filter_obj is None:
            raise RuntimeError("No filter set. Call set_filter() first.")

        if image_array.ndim < 3:
            raise ValueError("Photos must be in color, meaning at least 3 channels")

        # NOTE: Original code names these width,height,channels but numpy images are (H,W,C).
        height, width, channels = image_array.shape
        if channels < 3:
            raise ValueError("Photos must have at least 3 channels (RGB)")

        filt = self.filter_obj

        p_r = filt.get_r()
        p_g = filt.get_g()
        p_b = filt.get_b()
        p_c = filt.get_c()

        # Keep dtype=float and shape logic the same.
        filter_array = np.zeros((height, width, 3), dtype=float)

        filter_array[:, :, 0] = p_r(image_array[:, :, 0])
        filter_array[:, :, 1] = p_g(image_array[:, :, 1])
        filter_array[:, :, 2] = p_b(image_array[:, :, 2])

        filter_array = filter_array.clip(0, 255)
        filter_array = p_c(filter_array)

        filter_array = np.ceil(filter_array).clip(0, 255)
        return filter_array.astype(np.uint8)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply a random curve filter to an image and save as PNG."
    )
    parser.add_argument("imagefile", type=Path, help="Input image path")
    parser.add_argument("name", type=str, help="Output filename prefix (without extension)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)

    img_filter = RandFilter()
    im = Image.open(args.imagefile)

    image_array = np.array(im)

    manager = FilterManager()
    manager.set_filter(img_filter)

    filtered = manager.apply_filter(image_array)
    out_image = Image.fromarray(filtered)

    out_path = Path(f"{args.name}.png")
    out_image.save(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
