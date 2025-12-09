"""
Concussion Recovery Trend Analysis

This script loads concussion recovery data from an Excel file and visualizes
trends in Z-scores (zr1x, zr2x, zr1y, zr2y, zr1z, zr2z) over time for each subject.
Trend indicators help clinicians assess recovery status and make return-to-play decisions.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from datetime import datetime
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import tempfile


class ConcussionTrendAnalyzer:
    """Analyzes and visualizes concussion recovery trends from Z-score data."""
    
    def __init__(self, excel_path, output_dir='graphs'):
        """
        Initialize the analyzer with data from Excel file.
        
        Parameters:
        -----------
        excel_path : str
            Path to the Excel file containing concussion data
        output_dir : str
            Directory to save output graphs (default: 'graphs')
        """
        self.excel_path = excel_path
        self.output_dir = output_dir
        self.df = None
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_dir, exist_ok=True)
        
        self.load_data()
    
    def load_data(self):
        """Load data from Excel file."""
        print(f"Loading data from {self.excel_path}...")
        self.df = pd.read_excel(self.excel_path)
        
        # Ensure date column is datetime
        if 'date' in self.df.columns:
            self.df['date'] = pd.to_datetime(self.df['date'])
        elif 'time_recording' in self.df.columns:
            self.df['date'] = pd.to_datetime(self.df['time_recording'])
        
        # Sort by subject and date
        self.df = self.df.sort_values(['subjectid', 'date']).reset_index(drop=True)
        
        print(f"Loaded {len(self.df)} records for {self.df['subjectid'].nunique()} subjects")
    
    def calculate_trend(self, values, window=3):
        """
        Calculate trend direction for a series of values.
        
        Parameters:
        -----------
        values : array-like
            Series of Z-score values
        window : int
            Number of recent points to consider for trend (default: 3)
        
        Returns:
        --------
        str : Trend indicator
            'worsening' - values are increasing
            'normal' - values are within normal range (Z < 2) and stable
            'improving' - values are above normal (Z >= 2) but declining
        """
        if len(values) < 2:
            return 'normal'
        
        # Use last 'window' points for trend calculation
        recent_values = values[-window:] if len(values) >= window else values
        
        # Calculate slope (trend direction)
        x = np.arange(len(recent_values))
        slope = np.polyfit(x, recent_values, 1)[0]
        
        # Get current value
        current_value = values.iloc[-1] if hasattr(values, 'iloc') else values[-1]
        
        # Determine trend
        if slope > 0.1:  # Increasing trend
            return 'worsening'
        elif current_value >= 2 and slope < -0.1:  # Above normal but declining
            return 'improving'
        else:  # Normal range or stable
            return 'normal'
    
    def calculate_trend_at_point(self, values, index, window=3):
        """
        Calculate trend direction at a specific point in the series.
        The trend represents the change FROM the previous point TO the current point.
        
        Parameters:
        -----------
        values : array-like
            Series of Z-score values
        index : int
            Index of the point to calculate trend for
        window : int
            Not used, kept for compatibility
        
        Returns:
        --------
        str : Trend indicator
        """
        if len(values) < 2:
            return 'normal'
        
        # Get current value
        current_value = values.iloc[index] if hasattr(values, 'iloc') else values[index]
        
        # For the first point, we can't calculate a trend
        if index == 0:
            return 'normal'
        
        # Calculate the immediate change from previous point
        previous_value = values.iloc[index - 1] if hasattr(values, 'iloc') else values[index - 1]
        immediate_change = current_value - previous_value
        
        # Use a threshold to avoid noise from small fluctuations
        change_threshold = 0.15
        
        # Determine trend based on immediate change
        if immediate_change > change_threshold:  # Value increased
            return 'worsening'
        elif immediate_change < -change_threshold:  # Value decreased
            # If current value is above normal (Z >= 2) and decreasing, it's improving
            if current_value >= 2:
                return 'improving'
            # If previous value was above normal (>= 2) and we're coming down, it's improving
            elif previous_value >= 2:
                return 'improving'  # Coming down from abnormal level
            else:
                # Value decreased but both are in normal range - consider normal
                return 'normal'
        else:  # Stable (change is small, within threshold)
            return 'normal'
    
    def get_trend_arrow(self, trend):
        """
        Get arrow symbol and color for trend.
        
        Parameters:
        -----------
        trend : str
            Trend indicator ('worsening', 'normal', 'improving')
        
        Returns:
        --------
        tuple : (arrow_symbol, color)
        """
        if trend == 'worsening':
            return ('↑', 'red')
        elif trend == 'improving':
            return ('↓', 'orange')
        else:  # normal
            return ('→', 'green')
    
    def plot_subject_trends(self, subject_id, axes=['x'], save_path=None):
        """
        Plot Z-score trends for a specific subject.
        
        Parameters:
        -----------
        subject_id : int
            Subject ID to plot
        axes : list
            List of axes to plot ('x', 'y', 'z')
        save_path : str, optional
            Path to save the figure
        """
        subject_data = self.df[self.df['subjectid'] == subject_id].copy()
        
        if len(subject_data) == 0:
            print(f"No data found for subject {subject_id}")
            return
        
        # Determine number of subplots
        n_axes = len(axes)
        fig, axes_plots = plt.subplots(n_axes, 1, figsize=(12, 4 * n_axes))
        
        if n_axes == 1:
            axes_plots = [axes_plots]
        
        # Plot each axis
        for idx, axis in enumerate(axes):
            ax = axes_plots[idx]
            
            # Get Z-score columns for this axis
            zr1_col = f'zr1{axis}'
            zr2_col = f'zr2{axis}'
            
            if zr1_col not in subject_data.columns or zr2_col not in subject_data.columns:
                print(f"Columns {zr1_col} or {zr2_col} not found in data")
                continue
            
            # Plot R1 and R2 trends
            dates = subject_data['date']
            zr1_values = subject_data[zr1_col]
            zr2_values = subject_data[zr2_col]
            
            ax.plot(dates, zr1_values, 'o-', label=f'R1 {axis.upper()}', linewidth=2, markersize=6)
            ax.plot(dates, zr2_values, 's-', label=f'R2 {axis.upper()}', linewidth=2, markersize=6)
            
            # Add reference lines
            ax.axhline(y=1, color='gray', linestyle='--', alpha=0.5, label='Z=1 (Normal threshold)')
            ax.axhline(y=2, color='red', linestyle='--', alpha=0.5, label='Z=2 (2 SD threshold)')
            ax.axhline(y=0, color='black', linestyle='-', alpha=0.3, linewidth=0.5)
            
            # Add trend arrows at each data point
            # Calculate y-axis range for better offset calculation
            y_min = min(zr1_values.min(), zr2_values.min())
            y_max = max(zr1_values.max(), zr2_values.max())
            y_range = y_max - y_min if y_max != y_min else 1
            offset_factor = y_range * 0.08  # 8% of range as offset
            
            for i in range(len(dates)):
                # Calculate trend at this point for R1
                trend_r1 = self.calculate_trend_at_point(zr1_values, i)
                arrow_r1, color_r1 = self.get_trend_arrow(trend_r1)
                
                # Calculate trend at this point for R2
                trend_r2 = self.calculate_trend_at_point(zr2_values, i)
                arrow_r2, color_r2 = self.get_trend_arrow(trend_r2)
                
                # Add arrows above/below each point
                date_val = dates.iloc[i]
                zr1_val = zr1_values.iloc[i]
                zr2_val = zr2_values.iloc[i]
                
                # Determine offset to place arrows above R1 and below R2
                offset_r1 = max(0.5, offset_factor)  # R1 arrows above
                offset_r2 = -max(0.5, offset_factor)  # R2 arrows below
                
                # Add R1 arrow above the point
                ax.text(date_val, zr1_val + offset_r1, arrow_r1,
                       color=color_r1, fontsize=14, fontweight='bold',
                       ha='center', va='bottom')
                
                # Add R2 arrow below the point
                ax.text(date_val, zr2_val + offset_r2, arrow_r2,
                       color=color_r2, fontsize=14, fontweight='bold',
                       ha='center', va='top')
            
            # Formatting
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel(f'Z-Score ({axis.upper()}-axis)', fontsize=12)
            ax.set_title(f'Subject {subject_id} - {axis.upper()}-axis Z-Score Trends', fontsize=14, fontweight='bold')
            ax.legend(loc='best', fontsize=10)
            ax.grid(True, alpha=0.3)
            ax.set_ylim([-4, max(6, max(zr1_values.max(), zr2_values.max()) + 1)])
        
        plt.tight_layout()
        
        if save_path:
            # Ensure directory exists and overwrite if file exists
            os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else '.', exist_ok=True)
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Figure saved to {save_path}")
        
        # Only show plot if in interactive environment
        try:
            plt.show(block=False)
        except:
            pass
        finally:
            plt.close()
    
    def plot_all_subjects_summary(self, axis='x', save_path=None):
        """
        Create a summary plot showing all subjects' trends.
        
        Parameters:
        -----------
        axis : str
            Axis to plot ('x', 'y', 'z')
        save_path : str, optional
            Path to save the figure
        """
        zr1_col = f'zr1{axis}'
        zr2_col = f'zr2{axis}'
        
        if zr1_col not in self.df.columns or zr2_col not in self.df.columns:
            print(f"Columns {zr1_col} or {zr2_col} not found in data")
            return
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
        
        # Plot R1 trends for all subjects
        for subject_id in self.df['subjectid'].unique():
            subject_data = self.df[self.df['subjectid'] == subject_id].sort_values('date')
            if len(subject_data) > 0:
                ax1.plot(subject_data['date'], subject_data[zr1_col], 
                        'o-', alpha=0.6, linewidth=1, markersize=3, label=f'Subject {subject_id}')
        
        ax1.axhline(y=1, color='gray', linestyle='--', alpha=0.5, linewidth=2)
        ax1.axhline(y=2, color='red', linestyle='--', alpha=0.5, linewidth=2)
        ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3, linewidth=0.5)
        ax1.set_xlabel('Date', fontsize=12)
        ax1.set_ylabel(f'Z-Score R1 ({axis.upper()}-axis)', fontsize=12)
        ax1.set_title(f'All Subjects - R1 {axis.upper()}-axis Z-Score Trends', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8, ncol=2)
        
        # Plot R2 trends for all subjects
        for subject_id in self.df['subjectid'].unique():
            subject_data = self.df[self.df['subjectid'] == subject_id].sort_values('date')
            if len(subject_data) > 0:
                ax2.plot(subject_data['date'], subject_data[zr2_col], 
                        's-', alpha=0.6, linewidth=1, markersize=3, label=f'Subject {subject_id}')
        
        ax2.axhline(y=1, color='gray', linestyle='--', alpha=0.5, linewidth=2)
        ax2.axhline(y=2, color='red', linestyle='--', alpha=0.5, linewidth=2)
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3, linewidth=0.5)
        ax2.set_xlabel('Date', fontsize=12)
        ax2.set_ylabel(f'Z-Score R2 ({axis.upper()}-axis)', fontsize=12)
        ax2.set_title(f'All Subjects - R2 {axis.upper()}-axis Z-Score Trends', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8, ncol=2)
        
        plt.tight_layout()
        
        if save_path:
            # Ensure directory exists and overwrite if file exists
            os.makedirs(os.path.dirname(save_path) if os.path.dirname(save_path) else '.', exist_ok=True)
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Figure saved to {save_path}")
        
        # Only show plot if in interactive environment
        try:
            plt.show(block=False)
        except:
            pass
        finally:
            plt.close()
    
    def generate_trend_report(self, subject_id=None):
        """
        Generate a text report of trends for a subject or all subjects.
        
        Parameters:
        -----------
        subject_id : int, optional
            Subject ID to report on. If None, reports on all subjects.
        """
        if subject_id is not None:
            subjects = [subject_id]
        else:
            subjects = self.df['subjectid'].unique()
        
        print("\n" + "="*80)
        print("CONCUSSION RECOVERY TREND REPORT")
        print("="*80)
        
        for subj_id in subjects:
            subject_data = self.df[self.df['subjectid'] == subj_id].sort_values('date')
            
            if len(subject_data) == 0:
                continue
            
            print(f"\nSubject {subj_id}:")
            print(f"  Total recordings: {len(subject_data)}")
            print(f"  Date range: {subject_data['date'].min().date()} to {subject_data['date'].max().date()}")
            
            for axis in ['x', 'y', 'z']:
                zr1_col = f'zr1{axis}'
                zr2_col = f'zr2{axis}'
                
                if zr1_col not in subject_data.columns:
                    continue
                
                zr1_values = subject_data[zr1_col]
                zr2_values = subject_data[zr2_col]
                
                trend_r1 = self.calculate_trend(zr1_values)
                trend_r2 = self.calculate_trend(zr2_values)
                
                arrow_r1, color_r1 = self.get_trend_arrow(trend_r1)
                arrow_r2, color_r2 = self.get_trend_arrow(trend_r2)
                
                current_r1 = zr1_values.iloc[-1]
                current_r2 = zr2_values.iloc[-1]
                
                print(f"\n  {axis.upper()}-axis:")
                print(f"    R1: Z={current_r1:.2f}  Trend: {arrow_r1} ({trend_r1})")
                print(f"    R2: Z={current_r2:.2f}  Trend: {arrow_r2} ({trend_r2})")
        
        print("\n" + "="*80)
    
    def classify_z_score(self, z_value):
        """
        Classify a Z-score value into categories.
        
        Parameters:
        -----------
        z_value : float
            Z-score value
        
        Returns:
        --------
        str : Classification ('Abnormal', 'Intermediate', 'Normal')
        """
        if z_value > 2:
            return 'Abnormal'
        elif z_value > 1:
            return 'Intermediate'
        else:
            return 'Normal'
    
    def get_status_code(self, z_value):
        """
        Get abbreviated status code for a Z-score.
        
        Parameters:
        -----------
        z_value : float
            Z-score value
        
        Returns:
        --------
        str : Status code ('A' for Abnormal, 'I' for Intermediate, 'N' for Normal)
        """
        if z_value > 2:
            return 'A'
        elif z_value > 1:
            return 'I'
        else:
            return 'N'
    
    def format_z_score(self, z_value, sig_digits=2):
        """
        Format Z-score to specified significant digits.
        
        Parameters:
        -----------
        z_value : float
            Z-score value
        sig_digits : int
            Number of significant digits (default: 2)
        
        Returns:
        --------
        str : Formatted Z-score string
        """
        if z_value == 0:
            return "0.0"
        
        # Calculate the order of magnitude
        magnitude = np.floor(np.log10(abs(z_value)))
        
        # Calculate the number of decimal places needed
        decimal_places = max(0, sig_digits - int(magnitude) - 1)
        
        # Format with appropriate precision
        return f"{z_value:.{decimal_places}f}".rstrip('0').rstrip('.')
    
    def compare_to_previous(self, current_value, previous_value, current_class, previous_class):
        """
        Compare current reading to previous reading.
        
        Parameters:
        -----------
        current_value : float
            Current Z-score value
        previous_value : float
            Previous Z-score value
        current_class : str
            Classification of current value
        previous_class : str
            Classification of previous value
        
        Returns:
        --------
        str : Comparison result ('Worse', 'No change', 'Improving')
        """
        # Special case: if both are normal, it's "Normal, no change"
        if current_class == 'Normal' and previous_class == 'Normal':
            return 'No change'
        
        # Calculate change
        change = current_value - previous_value
        change_threshold = 0.15
        
        if change > change_threshold:
            return 'Worse'
        elif change < -change_threshold:
            return 'Improving'
        else:
            return 'No change'
    
    def generate_progressive_physician_report(self, subject_id, axis='x', save_to_file=None):
        """
        Generate a progressive report showing what a physician would see at each recording date.
        For each day, shows only past and current recordings (simulating real-time assessment).
        
        Parameters:
        -----------
        subject_id : int
            Subject ID to generate report for
        axis : str
            Axis to report on ('x', 'y', 'z')
        save_to_file : str, optional
            Path to save the report to a text file
        """
        subject_data = self.df[self.df['subjectid'] == subject_id].sort_values('date').reset_index(drop=True)
        
        if len(subject_data) == 0:
            print(f"No data found for subject {subject_id}")
            return
        
        zr1_col = f'zr1{axis}'
        zr2_col = f'zr2{axis}'
        
        if zr1_col not in subject_data.columns or zr2_col not in subject_data.columns:
            print(f"Columns {zr1_col} or {zr2_col} not found in data")
            return
        
        # Prepare output
        output_lines = []
        output_lines.append("="*100)
        output_lines.append(f"PROGRESSIVE PHYSICIAN REPORT - Subject {subject_id} - {axis.upper()}-axis")
        output_lines.append("="*100)
        output_lines.append("This report simulates what a physician would see at each recording date,")
        output_lines.append("showing only past and current recordings (not future data).")
        output_lines.append("")
        
        # Process each recording date progressively
        for i in range(len(subject_data)):
            # Get data up to and including current recording
            current_data = subject_data.iloc[:i+1].copy()
            current_date = subject_data.iloc[i]['date']
            current_r1 = subject_data.iloc[i][zr1_col]
            current_r2 = subject_data.iloc[i][zr2_col]
            
            # Classify current readings
            r1_class = self.classify_z_score(current_r1)
            r2_class = self.classify_z_score(current_r2)
            
            # Compare to previous (if available)
            if i > 0:
                previous_r1 = subject_data.iloc[i-1][zr1_col]
                previous_r2 = subject_data.iloc[i-1][zr2_col]
                prev_r1_class = self.classify_z_score(previous_r1)
                prev_r2_class = self.classify_z_score(previous_r2)
                
                r1_comparison = self.compare_to_previous(current_r1, previous_r1, r1_class, prev_r1_class)
                r2_comparison = self.compare_to_previous(current_r2, previous_r2, r2_class, prev_r2_class)
            else:
                r1_comparison = "Initial reading"
                r2_comparison = "Initial reading"
            
            # Format the report for this date
            output_lines.append(f"\n{'='*100}")
            output_lines.append(f"Recording Date: {current_date.strftime('%Y-%m-%d %H:%M:%S')}")
            output_lines.append(f"{'='*100}")
            output_lines.append(f"\nCURRENT READING:")
            output_lines.append(f"  R1 {axis.upper()}: Z = {current_r1:.3f} -> {r1_class}")
            output_lines.append(f"  R2 {axis.upper()}: Z = {current_r2:.3f} -> {r2_class}")
            output_lines.append(f"\nCOMPARISON TO PREVIOUS READING:")
            output_lines.append(f"  R1 {axis.upper()}: {r1_comparison}")
            output_lines.append(f"  R2 {axis.upper()}: {r2_comparison}")
            
            # Show summary statement
            if r1_comparison == "Initial reading":
                output_lines.append(f"\nSUMMARY: Initial recording. R1: {r1_class}, R2: {r2_class}.")
            else:
                # Create summary statements
                r1_summary = f"R1: {r1_class}"
                if r1_comparison == "No change" and r1_class == "Normal":
                    r1_summary += ", no change"
                elif r1_comparison == "Worse":
                    r1_summary += ", worse"
                elif r1_comparison == "Improving":
                    r1_summary += ", improving"
                else:
                    r1_summary += f", {r1_comparison.lower()}"
                
                r2_summary = f"R2: {r2_class}"
                if r2_comparison == "No change" and r2_class == "Normal":
                    r2_summary += ", no change"
                elif r2_comparison == "Worse":
                    r2_summary += ", worse"
                elif r2_comparison == "Improving":
                    r2_summary += ", improving"
                else:
                    r2_summary += f", {r2_comparison.lower()}"
                
                output_lines.append(f"\nSUMMARY: {r1_summary}. {r2_summary}.")
            
            # Show historical context (all previous readings) - includes all three axes
            if i > 0:
                output_lines.append(f"\nHISTORICAL RECORDINGS (up to this date):")
                # Header row
                header = f"  {'Date':<12}"
                for ax in ['X', 'Y', 'Z']:
                    header += f"  R1-{ax}  R2-{ax}"
                output_lines.append(header)
                output_lines.append("  " + "-" * 100)
                
                # Data rows
                for j in range(i+1):
                    hist_date = subject_data.iloc[j]['date'].strftime('%Y-%m-%d')
                    row = f"  {hist_date:<12}"
                    
                    # Add data for each axis
                    for ax in ['x', 'y', 'z']:
                        zr1_ax_col = f'zr1{ax}'
                        zr2_ax_col = f'zr2{ax}'
                        hist_r1 = subject_data.iloc[j][zr1_ax_col]
                        hist_r2 = subject_data.iloc[j][zr2_ax_col]
                        hist_r1_status = self.get_status_code(hist_r1)
                        hist_r2_status = self.get_status_code(hist_r2)
                        hist_r1_formatted = self.format_z_score(hist_r1, sig_digits=3)
                        hist_r2_formatted = self.format_z_score(hist_r2, sig_digits=3)
                        
                        # Format: Z-score followed by status code (e.g., "-1.48 N" or "2.31 A")
                        # Use consistent width for each column (e.g., 8 chars: 6 for number + space + 1 for status)
                        row += f"  {hist_r1_formatted:>6} {hist_r1_status}  {hist_r2_formatted:>6} {hist_r2_status}"
                    
                    marker = " <-- Current" if j == i else ""
                    output_lines.append(row + marker)
        
        output_lines.append(f"\n{'='*100}")
        output_lines.append("End of Report")
        output_lines.append(f"{'='*100}\n")
        
        # Print to console
        report_text = "\n".join(output_lines)
        print(report_text)
        
        # Save to file if requested
        if save_to_file:
            os.makedirs(os.path.dirname(save_to_file) if os.path.dirname(save_to_file) else '.', exist_ok=True)
            with open(save_to_file, 'w') as f:
                f.write(report_text)
            print(f"\nReport saved to {save_to_file}")
    
    def generate_progressive_physician_report_pdf(self, subject_id, axis='x', save_to_file=None):
        """
        Generate a progressive PDF report showing what a physician would see at each recording date.
        Uses professional PDF tables for formatting.
        
        Parameters:
        -----------
        subject_id : int
            Subject ID to generate report for
        axis : str
            Axis to report on ('x', 'y', 'z')
        save_to_file : str, optional
            Path to save the PDF file (default: graphs/subject_{id}_{axis}_progressive_report.pdf)
        """
        subject_data = self.df[self.df['subjectid'] == subject_id].sort_values('date').reset_index(drop=True)
        
        if len(subject_data) == 0:
            print(f"No data found for subject {subject_id}")
            return
        
        zr1_col = f'zr1{axis}'
        zr2_col = f'zr2{axis}'
        
        if zr1_col not in subject_data.columns or zr2_col not in subject_data.columns:
            print(f"Columns {zr1_col} or {zr2_col} not found in data")
            return
        
        # Set up PDF file path
        if save_to_file is None:
            save_to_file = os.path.join(self.output_dir, f'subject_{subject_id}_{axis}_axis_progressive_report.pdf')
        
        os.makedirs(os.path.dirname(save_to_file) if os.path.dirname(save_to_file) else '.', exist_ok=True)
        
        # Create PDF document
        doc = SimpleDocTemplate(save_to_file, pagesize=letter,
                               rightMargin=0.5*inch, leftMargin=0.5*inch,
                               topMargin=0.5*inch, bottomMargin=0.5*inch)
        
        # Container for the 'Flowable' objects
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=12,
            alignment=TA_CENTER
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=6,
            spaceBefore=12
        )
        normal_style = styles['Normal']
        
        # Add logo if it exists
        logo_path = os.path.join('images', 'MR_logo_transparent_background.png')
        if os.path.exists(logo_path):
            try:
                # Stretch logo width - use wider aspect ratio
                logo_img = Image(logo_path, width=4*inch, height=1*inch, kind='proportional')
                elements.append(logo_img)
                elements.append(Spacer(1, 0.2*inch))
            except:
                pass  # If logo can't be loaded, continue without it
        
        # Title
        title = Paragraph(f"MindRhythm MindSafe Results<br/>Subject {subject_id}", title_style)
        elements.append(title)
        elements.append(Spacer(1, 0.3*inch))
        
        # Store temporary plot files to clean up later
        temp_plot_files = []
        
        # Process each recording date progressively
        for i in range(len(subject_data)):
            current_date = subject_data.iloc[i]['date']
            current_r1 = subject_data.iloc[i][zr1_col]
            current_r2 = subject_data.iloc[i][zr2_col]
            
            # Classify current readings
            r1_class = self.classify_z_score(current_r1)
            r2_class = self.classify_z_score(current_r2)
            
            # Compare to previous (if available)
            if i > 0:
                previous_r1 = subject_data.iloc[i-1][zr1_col]
                previous_r2 = subject_data.iloc[i-1][zr2_col]
                prev_r1_class = self.classify_z_score(previous_r1)
                prev_r2_class = self.classify_z_score(previous_r2)
                
                r1_comparison = self.compare_to_previous(current_r1, previous_r1, r1_class, prev_r1_class)
                r2_comparison = self.compare_to_previous(current_r2, previous_r2, r2_class, prev_r2_class)
            else:
                r1_comparison = "Initial reading"
                r2_comparison = "Initial reading"
            
            # Recording date header
            date_heading = Paragraph(f"Recording Date: {current_date.strftime('%Y-%m-%d %H:%M:%S')}", heading_style)
            elements.append(date_heading)
            elements.append(Spacer(1, 0.1*inch))
            
            # Create and add combined plot (NSI + X, Y, Z axes) showing data up to current date
            if i > 0:  # Only show plot if there's more than one data point
                plot_path = self._create_combined_progressive_plot(subject_data.iloc[:i+1], current_date, subject_id)
                if plot_path and os.path.exists(plot_path):
                    # Adjust size to fit on page (letter size is 8.5x11 inches, with margins)
                    plot_img = Image(plot_path, width=6.5*inch, height=8.5*inch)
                    elements.append(Spacer(1, 0.1*inch))
                    elements.append(plot_img)
                    elements.append(Spacer(1, 0.2*inch))
                    # Store path for cleanup after PDF is built
                    temp_plot_files.append(plot_path)
            
            # Historical recordings table (all three axes)
            if i > 0:
                # Add page break before the historical recordings table
                elements.append(PageBreak())
                
                hist_heading = Paragraph(f"All Recordings for Subject {subject_id} as of {current_date.strftime('%Y-%m-%d')}", heading_style)
                elements.append(hist_heading)
                elements.append(Spacer(1, 0.1*inch))
                
                # Build table data
                table_data = []
                # Header row: Date, R1-X, R2-X, R1-Y, R2-Y, R1-Z, R2-Z
                header = ['Date', 'R1-X', 'R2-X', 'R1-Y', 'R2-Y', 'R1-Z', 'R2-Z']
                table_data.append(header)
                
                # Data rows
                for j in range(i+1):
                    hist_date = subject_data.iloc[j]['date'].strftime('%Y-%m-%d')
                    row = [hist_date]
                    
                    # Add data for each axis
                    for ax in ['x', 'y', 'z']:
                        zr1_ax_col = f'zr1{ax}'
                        zr2_ax_col = f'zr2{ax}'
                        hist_r1 = subject_data.iloc[j][zr1_ax_col]
                        hist_r2 = subject_data.iloc[j][zr2_ax_col]
                        hist_r1_status = self.get_status_code(hist_r1)
                        hist_r2_status = self.get_status_code(hist_r2)
                        hist_r1_formatted = self.format_z_score(hist_r1, sig_digits=3)
                        hist_r2_formatted = self.format_z_score(hist_r2, sig_digits=3)
                        
                        row.append(f'{hist_r1_formatted} {hist_r1_status}')
                        row.append(f'{hist_r2_formatted} {hist_r2_status}')
                    
                    table_data.append(row)
                
                # Create table with appropriate column widths
                col_widths = [1.0*inch] + [0.85*inch] * 6  # Date + 6 data columns
                hist_table = Table(table_data, colWidths=col_widths)
                
                # Style the table
                hist_table.setStyle(TableStyle([
                    # Header row
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                    # Data rows
                    ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                    ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ]))
                
                elements.append(hist_table)
                elements.append(Spacer(1, 0.3*inch))
            
            # Add page break except for last recording
            if i < len(subject_data) - 1:
                elements.append(PageBreak())
        
        # Build PDF
        doc.build(elements)
        
        # Clean up temporary plot files
        for plot_path in temp_plot_files:
            try:
                if os.path.exists(plot_path):
                    os.remove(plot_path)
            except:
                pass
        
        print(f"\nPDF report saved to {save_to_file}")
    
    def _create_combined_progressive_plot(self, data_subset, current_date, subject_id=None):
        """
        Create a combined plot with NSI and all three axes (X, Y, Z) stacked vertically.
        
        Parameters:
        -----------
        data_subset : DataFrame
            Subset of data up to current date
        current_date : datetime
            Current recording date
        subject_id : int, optional
            Subject ID to display on the plot
        
        Returns:
        --------
        str : Path to temporary plot file
        """
        try:
            dates = data_subset['date']
            
            # Create figure with 4 subplots stacked vertically with shared x-axis
            fig, axes = plt.subplots(4, 1, figsize=(10, 10), sharex=True)
            
            # Add overall title with subject number
            title_text = f'MindRhythm MindSafe Results up to {current_date.strftime("%Y-%m-%d")}'
            if subject_id is not None:
                title_text = f'Subject {subject_id}: {title_text}'
            fig.suptitle(title_text, fontsize=14, fontweight='bold', y=0.995)
            
            # Plot 1: NSI (Symptom Score) - Top
            if 'symp_score' in data_subset.columns:
                symp_scores = data_subset['symp_score']
                axes[0].plot(dates, symp_scores, 'o-', label='Symptom score', 
                           linewidth=2, markersize=6, color='cyan', markerfacecolor='black', 
                           markeredgecolor='black', markeredgewidth=1)
                axes[0].set_ylabel('Symptom score', fontsize=11, fontweight='bold')
                axes[0].set_title('Symptom Inventory Score', fontsize=12, fontweight='bold', pad=10)
                axes[0].grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
                axes[0].set_ylim([0, max(30, symp_scores.max() + 2) if len(symp_scores) > 0 else 30])
                axes[0].spines['top'].set_visible(False)
                axes[0].spines['right'].set_visible(False)
            
            # Plot 2: Z-axis (Vertical)
            if 'zr1z' in data_subset.columns and 'zr2z' in data_subset.columns:
                self._plot_axis_data(axes[1], dates, data_subset['zr1z'], data_subset['zr2z'], 
                                   'z', 'Vertical', current_date, show_legend=False)
            
            # Plot 3: Y-axis (A-P)
            if 'zr1y' in data_subset.columns and 'zr2y' in data_subset.columns:
                self._plot_axis_data(axes[2], dates, data_subset['zr1y'], data_subset['zr2y'], 
                                   'y', 'A-P', current_date, show_legend=False)
            
            # Plot 4: X-axis (Lateral)
            if 'zr1x' in data_subset.columns and 'zr2x' in data_subset.columns:
                self._plot_axis_data(axes[3], dates, data_subset['zr1x'], data_subset['zr2x'], 
                                   'x', 'Lateral', current_date, show_legend=True)
            
            # Set x-axis limits for all subplots
            if len(dates) > 0:
                date_min = dates.min()
                date_max = dates.max()
                date_range = (date_max - date_min).total_seconds() / 86400  # days
                padding = max(1, date_range * 0.1)  # 10% padding or at least 1 day
                xlim = [date_min - pd.Timedelta(days=padding), date_max + pd.Timedelta(days=padding)]
                
                for ax in axes:
                    ax.set_xlim(xlim)
                    ax.tick_params(axis='x', rotation=45)
            
            # Only show x-axis label on bottom plot
            for ax in axes[:-1]:
                ax.set_xlabel('')
                ax.tick_params(labelbottom=False)  # Hide x-axis labels on upper plots
            axes[-1].set_xlabel('Date', fontsize=11, fontweight='bold')
            
            # Adjust spacing between subplots to make them appear more unified
            plt.subplots_adjust(hspace=0.15, top=0.95, bottom=0.08, left=0.1, right=0.95)
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png', dir=self.output_dir)
            temp_path = temp_file.name
            temp_file.close()
            
            plt.savefig(temp_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            return temp_path
        except Exception as e:
            print(f"Error creating combined plot: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _plot_axis_data(self, ax, dates, zr1_values, zr2_values, axis, axis_label, current_date, show_legend=False):
        """
        Helper function to plot Z-score data for a single axis.
        
        Parameters:
        -----------
        ax : matplotlib axis
            Axis to plot on
        dates : Series
            Date values
        zr1_values : Series
            R1 Z-score values
        zr2_values : Series
            R2 Z-score values
        axis : str
            Axis identifier ('x', 'y', 'z')
        axis_label : str
            Label for the axis (e.g., 'Vertical', 'A-P', 'Lateral')
        current_date : datetime
            Current recording date
        show_legend : bool
            Whether to show the legend (only on last plot)
        """
        # Plot R1 and R2 trends
        ax.plot(dates, zr1_values, 'o-', label='R1', linewidth=2, markersize=6, 
               color='#ff69b4', markerfacecolor='green', markeredgecolor='green', markeredgewidth=1)
        ax.plot(dates, zr2_values, 's-', label='R2', linewidth=2, markersize=6, 
               color='blue', markerfacecolor='cyan', markeredgecolor='cyan', markeredgewidth=1)
        
        # Add reference lines (only add to legend on last plot)
        ax.axhline(y=0, color='black', linestyle='-', alpha=0.5, linewidth=1, 
                  label='Normal' if show_legend else '')
        ax.axhline(y=1, color='green', linestyle=':', alpha=0.7, linewidth=1)
        ax.axhline(y=2, color='blue', linestyle='--', alpha=0.7, linewidth=1, 
                  label='2 SD' if show_legend else '')
        
        # Add trend arrows at each data point
        y_min = min(zr1_values.min(), zr2_values.min())
        y_max = max(zr1_values.max(), zr2_values.max())
        y_range = y_max - y_min if y_max != y_min else 1
        offset_factor = y_range * 0.08
        
        for j in range(len(dates)):
            trend_r1 = self.calculate_trend_at_point(zr1_values, j)
            trend_r2 = self.calculate_trend_at_point(zr2_values, j)
            
            arrow_r1, color_r1 = self.get_trend_arrow(trend_r1)
            arrow_r2, color_r2 = self.get_trend_arrow(trend_r2)
            
            date_val = dates.iloc[j]
            zr1_val = zr1_values.iloc[j]
            zr2_val = zr2_values.iloc[j]
            
            offset_r1 = max(0.5, offset_factor)
            offset_r2 = -max(0.5, offset_factor)
            
            ax.text(date_val, zr1_val + offset_r1, arrow_r1,
                   color=color_r1, fontsize=10, fontweight='bold', ha='center', va='bottom')
            ax.text(date_val, zr2_val + offset_r2, arrow_r2,
                   color=color_r2, fontsize=10, fontweight='bold', ha='center', va='top')
        
        # Formatting - set y-axis label with axis name and Z score
        # Create label with axis name on first line, "Z score" on second line
        ax.set_ylabel(f'{axis_label} axis:\nZ score', fontsize=11, fontweight='bold', 
                     rotation=90, ha='center', va='bottom')
        ax.yaxis.set_label_coords(-0.08, 0.5)  # Position label on the left
        # Remove title
        ax.set_title('')
        if show_legend:
            ax.legend(loc='best', fontsize=9, frameon=True)
        ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        ax.set_ylim([min(-4, y_min - 1), max(15, y_max + 1)])
        # Remove top and right spines for cleaner look
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
    
    def _create_progressive_plot(self, data_subset, axis, current_date):
        """
        Create a plot showing data up to the current date.
        
        Parameters:
        -----------
        data_subset : DataFrame
            Subset of data up to current date
        axis : str
            Axis to plot ('x', 'y', 'z')
        current_date : datetime
            Current recording date
        
        Returns:
        --------
        str : Path to temporary plot file
        """
        try:
            zr1_col = f'zr1{axis}'
            zr2_col = f'zr2{axis}'
            
            if zr1_col not in data_subset.columns or zr2_col not in data_subset.columns:
                return None
            
            # Create figure
            fig, ax = plt.subplots(figsize=(8, 5))
            
            dates = data_subset['date']
            zr1_values = data_subset[zr1_col]
            zr2_values = data_subset[zr2_col]
            
            # Plot R1 and R2 trends
            ax.plot(dates, zr1_values, 'o-', label=f'R1 {axis.upper()}', linewidth=2, markersize=6, color='#3498db')
            ax.plot(dates, zr2_values, 's-', label=f'R2 {axis.upper()}', linewidth=2, markersize=6, color='#e74c3c')
            
            # Add reference lines
            ax.axhline(y=1, color='gray', linestyle='--', alpha=0.5, linewidth=1, label='Z=1 (Normal threshold)')
            ax.axhline(y=2, color='red', linestyle='--', alpha=0.5, linewidth=1, label='Z=2 (2 SD threshold)')
            ax.axhline(y=0, color='black', linestyle='-', alpha=0.3, linewidth=0.5)
            
            # Add trend arrows at each data point
            y_min = min(zr1_values.min(), zr2_values.min())
            y_max = max(zr1_values.max(), zr2_values.max())
            y_range = y_max - y_min if y_max != y_min else 1
            offset_factor = y_range * 0.08
            
            for j in range(len(dates)):
                trend_r1 = self.calculate_trend_at_point(zr1_values, j)
                trend_r2 = self.calculate_trend_at_point(zr2_values, j)
                
                arrow_r1, color_r1 = self.get_trend_arrow(trend_r1)
                arrow_r2, color_r2 = self.get_trend_arrow(trend_r2)
                
                date_val = dates.iloc[j]
                zr1_val = zr1_values.iloc[j]
                zr2_val = zr2_values.iloc[j]
                
                offset_r1 = max(0.5, offset_factor)
                offset_r2 = -max(0.5, offset_factor)
                
                ax.text(date_val, zr1_val + offset_r1, arrow_r1,
                       color=color_r1, fontsize=12, fontweight='bold', ha='center', va='bottom')
                ax.text(date_val, zr2_val + offset_r2, arrow_r2,
                       color=color_r2, fontsize=12, fontweight='bold', ha='center', va='top')
            
            # Formatting
            ax.set_xlabel('Date', fontsize=11, fontweight='bold')
            ax.set_ylabel(f'Z-Score ({axis.upper()}-axis)', fontsize=11, fontweight='bold')
            ax.set_title(f'{axis.upper()}-axis Z-Score Trends up to {current_date.strftime("%Y-%m-%d")}', 
                        fontsize=12, fontweight='bold', pad=15)
            ax.legend(loc='best', fontsize=9)
            ax.grid(True, alpha=0.3)
            ax.set_ylim([min(-4, y_min - 1), max(6, y_max + 1)])
            
            # Set x-axis limits to only show the date range of the subset data
            # This ensures the graph lengthens over time as more data is added
            if len(dates) > 0:
                date_min = dates.min()
                date_max = dates.max()
                # Add small padding on both sides for better visualization
                date_range = (date_max - date_min).total_seconds() / 86400  # days
                padding = max(1, date_range * 0.1)  # 10% padding or at least 1 day
                ax.set_xlim([date_min - pd.Timedelta(days=padding), 
                            date_max + pd.Timedelta(days=padding)])
            
            # Rotate x-axis labels for better readability
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png', dir=self.output_dir)
            temp_path = temp_file.name
            temp_file.close()
            
            plt.savefig(temp_path, dpi=150, bbox_inches='tight')
            plt.close()
            
            return temp_path
        except Exception as e:
            print(f"Error creating plot: {e}")
            return None


def main():
    """Main function to run the analysis."""
    # Path to Excel file
    excel_path = 'data_files/Aussie_1_2_focused_data_cases.xlsx'
    
    # Initialize analyzer
    analyzer = ConcussionTrendAnalyzer(excel_path)
    
    # Generate summary report for all subjects
    analyzer.generate_trend_report()
    
    # Plot trends for a few example subjects (you can modify this)
    example_subjects = analyzer.df['subjectid'].unique()[:5]  # First 5 subjects
    
    for subject_id in example_subjects:
        print(f"\nPlotting trends for Subject {subject_id}...")
        analyzer.plot_subject_trends(subject_id, axes=['x', 'y', 'z'], 
                                     save_path=os.path.join(analyzer.output_dir, f'subject_{subject_id}_trends.png'))
    
    # Create summary plot for all subjects (X-axis, most important per primer)
    print("\nCreating summary plot for all subjects (X-axis)...")
    analyzer.plot_all_subjects_summary(axis='x', save_path=os.path.join(analyzer.output_dir, 'all_subjects_x_axis_summary.png'))


if __name__ == '__main__':
    main()

