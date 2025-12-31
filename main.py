#!/usr/bin/env python3
"""
Apply a Photoshop .acv curves file to all images in an input folder and write results to an output folder.

What it does (keeps the original script's curve->polynomial behavior):
- Reads the .acv file (composite + RGB curves)
- Builds a Lagrange polynomial for Red, Green, Blue curves (same as your original script)
- Evaluates each polynomial on [0..255] to form per-channel LUTs
- Applies those LUTs to every input image (RGB), saves to output folder

Usage:
  python apply_acv_curves_folder.py \
    --input /path/to/in_images \
    --output /path/to/out_images \
    --curves /path/to/curve.acv

Optional:
  --recursive         (walk subfolders)
  --overwrite         (overwrite existing outputs)
  --extensions jpg jpeg png tif tiff webp bmp
  --print-polys       (print the polynomial expressions like the original script)
"""

import argparse
import os
import sys
import traceback
from pathlib import Path
from struct import unpack

import numpy as np
from scipy import interpolate
from PIL import Image


# --- Original logic (modernized to py3) --------------------------------------

def read_curve(acv_file):
    curve = []
    (number_of_points_in_curve,) = unpack("!h", acv_file.read(2))
    for _ in range(number_of_points_in_curve):
        y, x = unpack("!hh", acv_file.read(4))
        curve.append((x, y))
    return curve


def return_polynomial_coefficients(curve_list):
    xdata = [pt[0] for pt in curve_list]
    ydata = [pt[1] for pt in curve_list]
    np.set_printoptions(precision=6)
    np.set_printoptions(suppress=True)
    p = interpolate.lagrange(xdata, ydata)
    return p


def read_acv_curves(acv_path: Path):
    """
    Returns: (compositeCurve, redCurve, greenCurve, blueCurve)
    Each curve is a list of (x, y) points.
    """
    with acv_path.open("rb") as f:
        _, nr_curves = unpack("!hh", f.read(4))
        curves = [read_curve(f) for _ in range(nr_curves)]

    # Photoshop typically stores 4 curves: composite, red, green, blue
    # Keep the same indexing assumptions as the original script.
    compositeCurve = curves[0] if len(curves) > 0 else []
    redCurve = curves[1] if len(curves) > 1 else []
    greenCurve = curves[2] if len(curves) > 2 else []
    blueCurve = curves[3] if len(curves) > 3 else []
    return compositeCurve, redCurve, greenCurve, blueCurve


# --- Applying curves to images -----------------------------------------------

def polynomial_to_lut(poly, size=256):
    """
    Evaluate polynomial on integer domain [0..size-1], clip to [0..255], return uint8 LUT.
    """
    xs = np.arange(size, dtype=np.float64)
    ys = poly(xs)  # can be float, can exceed range
    ys = np.clip(ys, 0, 255)
    return ys.astype(np.uint8)


def apply_luts_to_rgb_image(
    img: Image.Image,
    lut_r: np.ndarray,
    lut_g: np.ndarray,
    lut_b: np.ndarray,
    lut_c: np.ndarray | None = None,
) -> Image.Image:
    """
    Apply per-channel LUTs to an RGB image using numpy indexing.
    """
    if img.mode != "RGB":
        img = img.convert("RGB")

    arr = np.asarray(img, dtype=np.uint8)  # (H, W, 3)
    # LUT apply via advanced indexing
    arr2 = arr.copy()
    arr2[..., 0] = lut_r[arr[..., 0]]
    arr2[..., 1] = lut_g[arr[..., 1]]
    arr2[..., 2] = lut_b[arr[..., 2]]
    if lut_c is not None:
        # Apply composite curve after per-channel adjustments.
        arr2[..., 0] = lut_c[arr2[..., 0]]
        arr2[..., 1] = lut_c[arr2[..., 1]]
        arr2[..., 2] = lut_c[arr2[..., 2]]
    return Image.fromarray(arr2, mode="RGB")


def iter_images(input_dir: Path, recursive: bool, extensions: set[str]):
    if recursive:
        it = input_dir.rglob("*")
    else:
        it = input_dir.glob("*")

    for p in it:
        if not p.is_file():
            continue
        if p.suffix.lower().lstrip(".") in extensions:
            yield p


def ensure_parent_dir(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)


def build_output_path(input_path: Path, input_root: Path, output_root: Path) -> Path:
    """
    Preserve relative structure under output_root.
    """
    rel = input_path.relative_to(input_root)
    return output_root / rel


def main():
    parser = argparse.ArgumentParser(description="Apply a Photoshop .acv curves file to a folder of images.")
    parser.add_argument("--input", required=True, help="Input folder containing images")
    parser.add_argument("--output", required=True, help="Output folder to write processed images")
    parser.add_argument("--curves", required=True, help="Path to .acv curves file")
    parser.add_argument("--recursive", action="store_true", help="Process images in subfolders")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite output files if they already exist")
    parser.add_argument(
        "--extensions",
        nargs="*",
        default=["jpg", "jpeg", "png", "tif", "tiff", "webp", "bmp"],
        help="File extensions to include (default: common image formats)",
    )
    parser.add_argument("--print-polys", action="store_true", help="Print RGB polynomials (like original script)")
    args = parser.parse_args()

    input_dir = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    curves_path = Path(args.curves).expanduser().resolve()
    extensions = {e.lower().lstrip(".") for e in args.extensions}

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"ERROR: input folder does not exist or is not a folder: {input_dir}", file=sys.stderr)
        os._exit(1)
    if not curves_path.exists() or not curves_path.is_file():
        print(f"ERROR: curves file does not exist: {curves_path}", file=sys.stderr)
        os._exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    compositeCurve, redCurve, greenCurve, blueCurve = read_acv_curves(curves_path)

    # Build polynomials (same behavior as original extraction)
    if not (redCurve and greenCurve and blueCurve):
        print("ERROR: .acv file did not contain expected RGB curves.", file=sys.stderr)
        os._exit(1)

    pRed = return_polynomial_coefficients(redCurve)
    pGreen = return_polynomial_coefficients(greenCurve)
    pBlue = return_polynomial_coefficients(blueCurve)
    pComposite = return_polynomial_coefficients(compositeCurve) if compositeCurve else None

    if args.print_polys:
        print("************* Red Curve *************")
        print(pRed)
        print("*************************************\n")
        print("************* Green Curve *************")
        print(pGreen)
        print("*************************************\n")
        print("************* Blue Curve *************")
        print(pBlue)
        print("*************************************\n")

    # LUTs from polynomials
    lut_r = polynomial_to_lut(pRed)
    lut_g = polynomial_to_lut(pGreen)
    lut_b = polynomial_to_lut(pBlue)
    lut_c = polynomial_to_lut(pComposite) if pComposite is not None else None

    # Process images
    count_total = 0
    count_done = 0
    count_skipped = 0
    count_failed = 0

    image_paths = list(iter_images(input_dir, args.recursive, extensions))
    count_total = len(image_paths)

    if count_total == 0:
        print("No images found to process.")
        return

    for i, in_path in enumerate(image_paths, start=1):
        out_path = build_output_path(in_path, input_dir, output_dir)
        ensure_parent_dir(out_path)

        if out_path.exists() and not args.overwrite:
            count_skipped += 1
            print(f"[{i}/{count_total}] SKIP (exists): {out_path}")
            continue

        try:
            with Image.open(in_path) as img:
                out_img = apply_luts_to_rgb_image(img, lut_r, lut_g, lut_b, lut_c)

                # Save with same format as inferred from extension; Pillow uses extension to choose encoder
                out_img.save(out_path)

            count_done += 1
            print(f"[{i}/{count_total}] OK: {in_path.name} -> {out_path}")
        except Exception as e:
            count_failed += 1
            print(f"[{i}/{count_total}] FAIL: {in_path} ({e})", file=sys.stderr)

    print("\nDone.")
    print(f"Processed: {count_done}")
    print(f"Skipped:   {count_skipped}")
    print(f"Failed:    {count_failed}")
    print(f"Output:    {output_dir}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("ERROR, UNEXPECTED EXCEPTION", file=sys.stderr)
        print(str(e), file=sys.stderr)
        traceback.print_exc()
        os._exit(1)
