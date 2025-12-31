# ImageProcessing (ACV Curves)

A small, containerized tool to apply Photoshop `.acv` curves to every image in a folder.
You select a curves file, point to an input directory, and the processed images are
written to an output directory with the same filenames.

This project is intended for batch processing images with Photoshop-style curves,
but runs fully in Python (Pillow + NumPy + SciPy) and is packaged to run reliably
inside Docker.

```text
 ░▒▓██████▓▒░░▒▓█▓▒░░▒▓█▓▒░▒▓███████▓▒░░▒▓█▓▒░░▒▓█▓▒░▒▓████████▓▒░
░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░
░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░░▒▓█▓▒▒▓█▓▒░░▒▓█▓▒░
░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓███████▓▒░ ░▒▓█▓▒▒▓█▓▒░░▒▓██████▓▒░
░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░ ░▒▓█▓▓█▓▒░ ░▒▓█▓▒░
░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░ ░▒▓█▓▓█▓▒░ ░▒▓█▓▒░
 ░▒▓██████▓▒░ ░▒▓██████▓▒░░▒▓█▓▒░░▒▓█▓▒░  ░▒▓██▓▒░  ░▒▓████████▓▒░
```

## What it does

- Reads a Photoshop `.acv` file (composite + RGB curves)
- Builds Lagrange polynomials for the curves
- Converts those polynomials into per-channel lookup tables (LUTs)
- Applies the LUTs to each image in the input folder
- Writes the results to the output folder

If your `.acv` file only has a composite curve, that composite curve is applied
after the per-channel RGB curves so the overall contrast change is visible.

## Quick start (recommended)

1) Put your images in the `input/` folder.
2) Put one or more `.acv` files in the `curves/` folder.
3) Run:

```bash
make run
```

You will be prompted to select a curve file. The output images are written to
`output/`.

## Run with Docker (manual)

You can run the container directly if you prefer not to use `make`:

```bash
docker compose run --rm acv-curves \
  --input /input \
  --output /output \
  --curves /curves/your-curve.acv \
  --overwrite
```

## Run locally (without Docker)

You can run the Python script directly if you have Python 3.11+ and SciPy installed:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 main.py \
  --input ./input \
  --output ./output \
  --curves ./curves/your-curve.acv \
  --overwrite
```

## Command-line options

The main script supports the following options:

- `--input` (required): Input folder containing images
- `--output` (required): Output folder to write processed images
- `--curves` (required): Path to the `.acv` curves file
- `--recursive`: Walk subfolders under the input folder
- `--overwrite`: Overwrite existing outputs
- `--extensions`: File extensions to include (default: `jpg jpeg png tif tiff webp bmp`)
- `--print-polys`: Print the polynomial expressions for the RGB curves

Example:

```bash
python3 main.py \
  --input ./input \
  --output ./output \
  --curves ./curves/karmaura-test2.acv \
  --recursive \
  --overwrite
```

## Project structure

- `main.py` - Batch processor that reads `.acv` curves and applies them to images
- `read_curves_file.py` - Utility to print curve polynomials from an `.acv` file
- `curves/` - Place your `.acv` files here
- `input/` - Place your source images here
- `output/` - Processed images are written here
- `Dockerfile` / `docker-compose.yml` - Container build and run configuration
- `Makefile` - Interactive runner for selecting a curve file

## How curve files are applied

The `.acv` format typically stores multiple curves:

- Composite (overall) curve
- Red curve
- Green curve
- Blue curve

The pipeline in `main.py` does the following:

1) Reads all curves from the `.acv` file
2) Converts RGB curves to per-channel LUTs
3) Applies RGB LUTs to the image
4) Applies the composite curve as a final pass

This mirrors how composite curves in Photoshop alter overall tone after
per-channel adjustments.

## Tips

- If output images look unchanged, check whether the RGB curves are linear and
  only the composite curve is extreme. The composite curve is applied after RGB
  curves, so it should still be visible.
- Use `--overwrite` if you want to replace existing outputs; otherwise files will
  be skipped.

## Troubleshooting

- "No images found": Verify `input/` contains supported image types.
- "Curves file does not exist": Confirm the `.acv` file path and name.
- "No .acv files found": Put your curves in the `curves/` folder.
