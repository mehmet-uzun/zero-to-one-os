---
name: csv-data-summarizer
description: "Analyze CSV files and generate insights with statistics and visualizations. Use when the user provides a CSV file for analysis."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# CSV Data Summarizer

## Purpose
Analyze CSV/TSV data files to generate statistical summaries, identify patterns, and produce visualizations.

## Process

### Step 1: Load & Profile
- Read the file and detect delimiter, encoding
- Show shape (rows x columns)
- List column names, types, and sample values
- Check for missing values, duplicates

### Step 2: Statistical Summary
For numeric columns:
- Count, mean, median, std, min, max, quartiles
- Distribution shape (normal, skewed, bimodal)

For categorical columns:
- Unique values count
- Top 5 most frequent values
- Cardinality assessment

### Step 3: Insights
- Correlations between numeric columns
- Outlier detection (IQR method)
- Trend identification (if time-series)
- Groupby analysis for categorical splits

### Step 4: Visualization (if requested)
- Use D3.js or HTML/CSS charts
- Histograms for distributions
- Scatter plots for correlations
- Bar charts for categorical comparisons
- Time series line charts

## Output Format
```
# Data Analysis: [filename]

## Overview
- Rows: X | Columns: Y
- Date range: [if applicable]

## Column Summary
| Column | Type | Missing | Unique | Sample |
|--------|------|---------|--------|--------|

## Key Findings
1. [Finding with supporting numbers]
2. [Finding with supporting numbers]

## Recommendations
- [Data quality issue to fix]
- [Further analysis suggested]
```
