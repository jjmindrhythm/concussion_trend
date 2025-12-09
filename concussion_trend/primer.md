# Always use virtual envirnment venv.
# Only use pyqtgraph for graphing; do not use the matplotlib library


# Concussion Recovery Trend Analysis - Project Primer

## Overview

This project aims to develop a Python-based visualization tool to help clinicians make return-to-play decisions for athletes recovering from sports-related concussions. The tool analyzes trends in brain resonant frequency measurements obtained through cranial accelerometry.

## Background

### Data Collection Method

- **Cranial Accelerometry**: Uses a 3-axis accelerometer (x, y, z axes) to measure shifts in brain resonant frequency
- **Measurement Principle**: Detects frequency shifts from vibrations induced by cardiac contraction
- **Frequency Analysis**: Uses Fast Fourier Transform (FFT) to analyze the amplitude at multiples of the cardiac contract rate (harmonics of the average heart rate)

### Key Metrics: R1 and R2 Ratios

The analysis calculates two critical ratios:
- **R1**: Ratio calculated from FFT amplitude measurements at specific heart rate harmonics
- **R2**: Another ratio calculated from FFT amplitude measurements at specific heart rate harmonics

These ratios are calculated for each axis (x, y, z), resulting in:
- R1x, R1y, R1z
- R2x, R2y, R2z

### Z-Score Normalization

All ratios are converted to Z-scores based on a reference group of normal subjects (subjects without concussion):
- **zr1x, zr1y, zr1z**: Z-scores for R1 ratios on each axis
- **zr2x, zr2y, zr2z**: Z-scores for R2 ratios on each axis

**Interpretation**: A Z-score > 2 indicates the ratio is 2 or more standard deviations beyond normal.

## Clinical Pattern

Based on analysis of the data, the typical recovery pattern shows:

1. **Days 1-3 post-concussion**: Z-scores of R1 and R2 ratios begin to rise
2. **Recovery period**: Z-scores typically fluctuate above and below the 2 SD threshold line, primarily in the X axis
3. **Recovery completion**: Z-scores eventually decline to Z < 1, indicating the brain has returned to normal

## Project Goals

### Primary Objective

Create a Python application that:
1. Loads data from the Excel spreadsheet (`Aussie_1_2_focused_data_cases.xlsx`)
2. Visualizes trends in R1 and R2 Z-scores over time for each subject
3. Provides intuitive visual indicators to help clinicians assess recovery status

### Visualization Requirements

The tool should display trend indicators using color-coded arrows:

- **🔴 Red Up Arrow (↑)**: Indicates the trend is **worsening** (Z-scores increasing)
- **🟢 Green Horizontal Arrow (→)**: Indicates the trend is **normal** (Z-scores within normal range, stable)
- **🟡 Yellow Down Arrow (↓)**: Indicates scores are **abnormal but declining** (Z-scores above normal but trending downward, which is positive)

### Data Structure

The Excel spreadsheet contains:
- Multiple subjects recovering from concussion
- Multiple time points per subject (recordings taken over time)
- Columns for Z-score values:
  - `zr1x`, `zr2x` (X-axis)
  - `zr1y`, `zr2y` (Y-axis)
  - `zr1z`, `zr2z` (Z-axis)

## Technical Requirements

1. **Data Loading**: Read Excel file using appropriate Python library (e.g., pandas, openpyxl)
2. **Trend Analysis**: Calculate trend direction for each subject's Z-scores over time
3. **Visualization**: Create plots showing:
   - Time series of Z-scores for each axis
   - Trend indicators (arrows) based on current trajectory
   - Reference lines at Z = 1 and Z = 2 for context
4. **User Interface**: Provide a way for clinicians to view trends as new recordings are added

## Clinical Use Case

Clinicians will receive data as each recording is performed. The visualization tool should:
- Clearly show whether a patient is improving, stable, or worsening
- Help determine when it's safe for an athlete to return to play
- Provide an intuitive, at-a-glance assessment of recovery status

## Next Steps

1. Examine the Excel file structure to understand data format
2. Develop Python code to load and parse the data
3. Implement trend calculation logic
4. Create visualization with trend indicators
5. Test with provided data to ensure accurate representation of recovery patterns

