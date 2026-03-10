# ECG Image Digitizer

A rule-based tool for extracting ECG waveforms from images and exporting clean traces, coordinate plots, and CSV data.

This project extracts the main ECG waveform from an image and generates a few useful outputs:

- a cleaned ECG crop
- a transparent trace image
- a coordinate-axis preview
- a CSV file with waveform coordinates

## Example

### Input Image

![Input ECG image](test.png)

### Extracted ECG

![Extracted ECG preview](test_ecg_preview.png)

### ECG With Axes

![ECG with coordinate axes](test_ecg_axes.png)

The current implementation is rule-based and works best for images where:

- the ECG waveform is dark
- the background is clearly brighter than the waveform
- labels and annotations are smaller than the main waveform
- borders can be identified as nearly full black rows or columns

## Requirements

- Python 3.10+ recommended
- Pillow

Install the dependency with:

```bash
pip install pillow
```

## Files

- `extract_ecg.py`: main script
- `test.png`: sample input image
- `test_ecg_crop.png`: cleaned ECG crop
- `test_ecg_trace.png`: transparent ECG trace
- `test_ecg_axes.png`: ECG preview with axes
- `test_ecg_points.csv`: extracted ECG coordinates

## Usage

Run the script on an ECG image:

```bash
python .\extract_ecg.py .\input.png
```

You can also override output paths:

```bash
python .\extract_ecg.py .\input.png --output-crop .\custom_crop.png --output-trace .\custom_trace.png --output-axes .\custom_axes.png --output-csv .\custom_points.csv
```

For the sample image in this repository:

```bash
python .\extract_ecg.py .\test.png
```

## Output Files

For an input file named `input.png`, the script writes:

- `input_ecg_crop.png`: cleaned crop containing the extracted ECG
- `input_ecg_trace.png`: transparent image with only the retained ECG pixels
- `input_ecg_axes.png`: white-background preview with x/y axes
- `input_ecg_points.csv`: extracted point coordinates

## Coordinate System

The CSV file uses pixel coordinates, not physical ECG units.

- origin: bottom-left corner of the cropped ECG region
- `x`: increases from left to right
- `y`: increases from bottom to top

Example:

```csv
x,y
2,52
3,52
4,52
```

## How It Works

The extraction pipeline is:

1. Detect dark pixels and build a binary mask.
2. Remove likely image borders by checking rows and columns that are almost completely dark.
3. Split the remaining dark pixels into connected components.
4. Keep only large components, which usually correspond to the ECG waveform and calibration pulse.
5. Rebuild a clean background column by column.
6. Save the crop, trace image, preview image, and coordinate CSV.

## Notes and Limitations

- This tool is tuned for the sample image style in this repository.
- The `x, y` points in the CSV are a centerline-style approximation: for each image column, the script takes the median `y` of the retained ECG pixels.
- If the image has grid lines, low contrast, colored traces, heavy compression, or overlapping labels, the thresholds may need adjustment.
- The exported coordinates are pixel coordinates only. Converting them to time and voltage requires a known ECG scale.

## Possible Next Step

If you need physical ECG values instead of pixel coordinates, the next step is to calibrate the extracted curve using:

- the paper speed, for example `25 mm/s`
- the voltage scale, for example `10 mm/mV`
- or the calibration pulse visible in the image
