# Concussion Recovery Trend Analysis

This project provides Python tools to analyze and visualize concussion recovery trends using Z-scores from cranial accelerometry measurements.

## Overview

The analysis tool helps clinicians make return-to-play decisions for athletes recovering from sports-related concussions by:
- Loading Z-score data from Excel files
- Calculating trend directions (worsening, normal, improving)
- Visualizing trends with color-coded indicators
- Generating reports for individual subjects or all subjects

## Installation

1. Activate the virtual environment:
```bash
source venv/bin/activate
```

2. Install required packages:
```bash
# Use the venv's pip directly (recommended)
./venv/bin/python -m pip install -r requirements.txt

# OR after activating venv, use:
python -m pip install -r requirements.txt
```

**Note**: If you get `ModuleNotFoundError`, make sure you're using the venv's Python. You can verify by checking:
```bash
./venv/bin/python -m pip list  # Should show installed packages
```

## Usage

### Basic Usage

Run the main analysis script:
```bash
# Using the venv's Python directly (recommended)
./venv/bin/python concussion_trend_analysis.py

# OR after activating venv:
source venv/bin/activate
python concussion_trend_analysis.py
```

This will:
- Load data from `data_files/Aussie_1_2_focused_data_cases.xlsx`
- Generate a trend report for all subjects
- Create individual trend plots for the first 5 subjects
- Create a summary plot showing all subjects' X-axis trends

### Using the Analyzer Class

You can also use the `ConcussionTrendAnalyzer` class in your own scripts:

```python
from concussion_trend_analysis import ConcussionTrendAnalyzer

# Initialize analyzer
analyzer = ConcussionTrendAnalyzer('data_files/Aussie_1_2_focused_data_cases.xlsx')

# Generate report for a specific subject
analyzer.generate_trend_report(subject_id=3)

# Plot trends for a specific subject (saved to graphs/ folder)
analyzer.plot_subject_trends(subject_id=3, axes=['x', 'y', 'z'], 
                             save_path='graphs/subject_3_trends.png')

# Create summary plot for all subjects (saved to graphs/ folder)
analyzer.plot_all_subjects_summary(axis='x', save_path='graphs/all_subjects_summary.png')

# Generate progressive physician report (text format)
analyzer.generate_progressive_physician_report(subject_id=3, axis='z', 
                                              save_to_file='graphs/subject_3_report.txt')

# Generate progressive physician report (PDF format with professional tables)
analyzer.generate_progressive_physician_report_pdf(subject_id=3, axis='z', 
                                                   save_to_file='graphs/subject_3_report.pdf')
```

## Trend Indicators

The visualization uses color-coded arrows to indicate recovery status at **each recording data point**:

- **🔴 Red Up Arrow (↑)**: Worsening - Z-scores are increasing
- **🟢 Green Horizontal Arrow (→)**: Normal - Z-scores are within normal range (Z < 2) and stable
- **🟡 Yellow Down Arrow (↓)**: Improving - Z-scores are above normal (Z ≥ 2) but declining

Each data point on the plot shows two arrows:
- **R1 arrow** (above the point): Trend for R1 ratio
- **R2 arrow** (below the point): Trend for R2 ratio

The trend is calculated using a rolling window of the most recent data points, providing a dynamic view of recovery progression at each measurement.

## Data Format

The Excel file should contain the following columns:
- `subjectid`: Subject identifier
- `date` or `time_recording`: Date/time of recording
- `zr1x`, `zr2x`: Z-scores for R1 and R2 ratios on X-axis
- `zr1y`, `zr2y`: Z-scores for R1 and R2 ratios on Y-axis
- `zr1z`, `zr2z`: Z-scores for R1 and R2 ratios on Z-axis

## Reference Thresholds

- **Z = 1**: Normal threshold (brain returned to normal)
- **Z = 2**: 2 standard deviations threshold (abnormal)

## Output Files

The script generates all plots and reports in the `graphs/` subfolder:
- Individual subject trend plots: `graphs/subject_{id}_trends.png`
- Summary plots: `graphs/all_subjects_x_axis_summary.png`
- Progressive physician reports (text): `graphs/subject_{id}_{axis}_axis_progressive_report.txt`
- Progressive physician reports (PDF): `graphs/subject_{id}_{axis}_axis_progressive_report.pdf`
- Console reports with trend analysis

**Note**: All output files are saved to the `graphs/` directory and will overwrite existing files with the same name.

### Progressive Physician Reports

The progressive physician reports simulate what a clinician would see at each recording date, showing:
- Current reading classification (Abnormal Z>2, Intermediate 1<Z<2, Normal Z<1)
- Comparison to previous reading (Worse, No change, or Improving)
- Historical recordings table with all three axes (X, Y, Z) showing R1 and R2 values
- Professional PDF format with tables for easy reading

## Clinical Interpretation

Based on the analysis:
- Z-scores typically rise 1-3 days post-concussion
- During recovery, Z-scores fluctuate above and below the 2 SD threshold (primarily X-axis)
- Recovery is complete when Z-scores decline to Z < 1

