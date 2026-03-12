# ECG Image Digitizer

A rule-based ECG image digitization script that extracts the main waveform from an image and exports a clean crop, a transparent trace image, an axis preview, CSV coordinates, and intermediate step images.

## Features

- Extract dark ECG waveforms from an image
- Remove nearly full-row or full-column black borders automatically
- Separate waveform and noise with 8-neighborhood connected components
- Keep large connected regions as the main waveform
- Rebuild the background and export a clean result
- Save intermediate results for algorithm debugging

## Requirements

- Python 3.10+
- Pillow

Install the dependency:

```bash
pip install pillow
```

## Usage

Basic usage:

```bash
python .\extract_ecg.py .\input.png
```

Customize the final output paths:

```bash
python .\extract_ecg.py .\input.png --output-crop .\custom_crop.png --output-trace .\custom_trace.png --output-axes .\custom_axes.png --output-csv .\custom_points.csv
```

Customize the directory for intermediate step images:

```bash
python .\extract_ecg.py .\input.png --steps-dir .\debug_steps
```

Run the sample image included in this repository:

```bash
python .\extract_ecg.py .\test.png
```

## Output

For an input file named `input.png`, the script generates two groups of outputs.

Final outputs:

- `input_ecg_crop.png`: clean cropped ECG image
- `input_ecg_trace.png`: transparent trace image
- `input_ecg_axes.png`: preview image with coordinate axes
- `input_ecg_points.csv`: extracted pixel coordinates

Intermediate outputs, stored by default in `input_ecg_steps/`:

- `01_dark_mask.png`: binary mask of dark pixels
- `02_frame_window.png`: working window after border removal
- `03_components.png`: connected-component segmentation result
- `04_selected_components.png`: retained main waveform after area filtering
- `05_clean_background.png`: full image after background reconstruction

## Code Structure

- `extract_ecg.py`: command-line entry point
- `ecg_pipeline.py`: main pipeline orchestration and file export
- `ecg_algorithms.py`: separation logic and waveform point extraction
- `ecg_visualization.py`: intermediate step rendering and final preview rendering

## Algorithm Flowchart

```mermaid
flowchart TD
    A[Input ECG image] --> B[Step 1: Dark threshold segmentation<br/>Output 01_dark_mask.png]
    B --> C[Step 2: Detect nearly full-black border rows and columns<br/>Output 02_frame_window.png]
    C --> D[Step 3: 8-neighborhood connected-component segmentation<br/>Output 03_components.png]
    D --> E[Step 4: Filter noise by component area<br/>Output 04_selected_components.png]
    E --> F[Step 5: Estimate background column by column and rebuild the image<br/>Output 05_clean_background.png]
    F --> G[Crop the main waveform region<br/>Output *_ecg_crop.png]
    G --> H[Export transparent trace image<br/>Output *_ecg_trace.png]
    H --> I[Take median centerline per column and write CSV<br/>Output *_ecg_points.csv]
    I --> J[Render coordinate-axis preview<br/>Output *_ecg_axes.png]
```

## Algorithm Step Examples

Sample input:

![Input ECG image](test.png)

### Step 1. Dark Pixel Mask

Pixels with an average brightness below the threshold are marked as black to produce the initial binary mask.

![Step 1 dark mask](test_ecg_steps/01_dark_mask.png)

### Step 2. Frame Window Detection

Rows or columns that are almost entirely black are treated as image borders and excluded from the working region.

![Step 2 frame window](test_ecg_steps/02_frame_window.png)

### Step 3. Connected-Component Segmentation

Inside the working window, the script runs 8-neighborhood connected-component search. Different connected regions are shown with different colors.

![Step 3 connected components](test_ecg_steps/03_components.png)

### Step 4. Keep the Main Waveform

Small connected regions are removed as noise, leaving the main ECG waveform and other large required structures.

![Step 4 selected components](test_ecg_steps/04_selected_components.png)

### Step 5. Background Reconstruction

The background color is estimated column by column, and the retained waveform is pasted back onto the reconstructed background.

![Step 5 clean background](test_ecg_steps/05_clean_background.png)

## Final Output Examples

### Cropped ECG

![Extracted ECG crop](test_ecg_crop.png)

### Axis Preview

![ECG with coordinate axes](test_ecg_axes.png)

## Coordinate Definition

The CSV uses pixel coordinates, not physical ECG units.

- The origin is at the bottom-left corner of the cropped image
- `x` increases from left to right
- `y` increases from bottom to top

Example:

```csv
x,y
2,52
3,52
4,52
```

## Conditions and Limitations

- The current implementation works best on ECG images with dark waveforms and a light background
- If the image contains strong grid lines, colored traces, compression noise, or overlapping text, the thresholds and filtering rules may need adjustment
- The `x, y` values in the CSV are centerline approximations: for each column, the script uses the median `y` of the retained waveform pixels
- If you need physical time and voltage values, you must additionally calibrate the result using paper speed, voltage scale, or a visible calibration pulse
