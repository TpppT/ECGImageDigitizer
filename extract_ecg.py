from __future__ import annotations

import argparse
from pathlib import Path

from ecg_pipeline import extract_ecg
from ecg_visualization import build_step_outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract ECG waveform from an image.")
    parser.add_argument("input", type=Path, help="Input image path")
    parser.add_argument(
        "--output-crop",
        type=Path,
        help="Output path for the cropped ECG image",
    )
    parser.add_argument(
        "--output-trace",
        type=Path,
        help="Output path for the transparent ECG trace image",
    )
    parser.add_argument(
        "--output-axes",
        type=Path,
        help="Output path for the ECG image with coordinate axes",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        help="Output path for the extracted ECG coordinates as CSV",
    )
    parser.add_argument(
        "--steps-dir",
        type=Path,
        help="Directory used to store intermediate step images",
    )
    args = parser.parse_args()

    input_path = args.input.resolve()
    stem = input_path.stem
    output_crop = args.output_crop or input_path.with_name(f"{stem}_ecg_crop.png")
    output_trace = args.output_trace or input_path.with_name(f"{stem}_ecg_trace.png")
    output_axes = args.output_axes or input_path.with_name(f"{stem}_ecg_axes.png")
    output_csv = args.output_csv or input_path.with_name(f"{stem}_ecg_points.csv")
    steps_dir = (
        args.steps_dir.resolve()
        if args.steps_dir
        else input_path.with_name(f"{stem}_ecg_steps")
    )
    steps_dir.mkdir(parents=True, exist_ok=True)
    step_outputs = build_step_outputs(steps_dir)

    bbox = extract_ecg(
        input_path,
        output_crop,
        output_trace,
        output_axes,
        output_csv,
        step_outputs,
    )
    print(f"crop_bbox={bbox}")
    print(f"crop_output={output_crop}")
    print(f"trace_output={output_trace}")
    print(f"axes_output={output_axes}")
    print(f"csv_output={output_csv}")
    print(f"steps_dir={steps_dir}")


if __name__ == "__main__":
    main()
