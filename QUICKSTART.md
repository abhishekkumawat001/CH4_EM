# Quick Start Guide

Get your Methane Emissions Monitoring System running in 10 minutes!

## 🚀 Setup (5 minutes)

### 1. Install Python Dependencies

```bash
cd methane-monitoring-pipeline
pip install -r requirements.txt
```

### 2. Register for Free Data Access

**A) Copernicus Data Space (for satellite data)**
1. Go to: https://dataspace.copernicus.eu/
2. Click "Register" → Create account (takes 1 minute)
3. Save your username and password

**B) Climate Data Store (for weather data)**
1. Go to: https://cds.climate.copernicus.eu/
2. Register → Create account
3. Get API key from: https://cds.climate.copernicus.eu/api-how-to
4. Create file `~/.cdsapirc`:

```
url: https://cds.climate.copernicus.eu/api/v2
key: YOUR_UID:YOUR_API_KEY
```

### 3. Configure Your Project

Edit `config.yaml`:

```yaml
# Add your Copernicus credentials
credentials:
  copernicus:
    username: "your_email@example.com"
    password: "your_password"

# Choose your region (or keep default Permian Basin)
region:
  name: "Permian Basin"
  bbox: [-104.5, 31.0, -102.5, 32.5]

# Set time period (keep it short for testing, e.g., 1 month)
timeframe:
  start_date: "2024-08-01"
  end_date: "2024-08-31"
```

## ▶️ Run the Pipeline (3 minutes)

```bash
python run_pipeline.py
```

This will:
1. ✓ Download satellite methane data
2. ✓ Download weather data
3. ✓ Process and align datasets
4. ✓ Detect anomalies using GMM
5. ✓ Generate visualizations and reports

**Expected output:**
```
==========================================
STEP 1: Downloading Satellite Methane Data
✓ Downloaded 45 methane data files

STEP 2: Downloading Weather Data
✓ Downloaded weather data

STEP 3: Processing and Aligning Data
✓ Data processed: 1,847 observations

STEP 4: Anomaly Detection
✓ Detected anomalies
  Normal: 1,654 (89.5%)
  Moderate: 156 (8.4%)
  High: 37 (2.0%)
==========================================
```

## 📊 View Results (1 minute)

### Launch the Dashboard

```bash
streamlit run dashboard/app.py
```

Opens at: http://localhost:8501

### Check Output Files

```
data/results/
├── methane_emissions_classified.csv  # Full dataset with classifications
├── anomaly_report.csv                 # High emission events only
├── emission_summary.json              # Statistics
└── plots/
    ├── timeseries_analysis.png
    └── statistical_analysis.png
```

## 🎯 What You Get

### 1. Interactive Dashboard
- Real-time filtering by date and category
- Time series visualization with anomaly highlighting
- Weather correlation analysis
- Downloadable reports

### 2. Anomaly Detection Results
- Classification: Normal / Moderate / High
- Statistical analysis
- Peak emission identification
- Weather correlations

### 3. Professional Visualizations
- Time series plots
- Distribution histograms
- Category breakdowns
- Weather correlation charts

## 🔧 Troubleshooting

### "No methane data found"
**Solution:** Try a different region or time period. Some areas have limited coverage.

```yaml
# Try Permian Basin (high coverage)
region:
  name: "Permian Basin"
  bbox: [-104.5, 31.0, -102.5, 32.5]
```

### "CDS API authentication failed"
**Solution:** Check your `~/.cdsapirc` file:
1. Verify UID and API key are correct
2. Accept terms of use at: https://cds.climate.copernicus.eu/

### "Pipeline runs but no anomalies detected"
**Solution:** This is normal if the region has low emissions. The system will still work and classify most data as "Normal".

### "Out of memory error"
**Solution:** Reduce the time window in `config.yaml`:
```yaml
timeframe:
  start_date: "2024-08-01"
  end_date: "2024-08-15"  # Shorter period
```

## 💡 Pro Tips

### 1. Test with Sample Data
If you want to skip the download step and test with generated data:

```bash
python run_pipeline.py --skip-download
```

This uses synthetic data for testing the analysis pipeline.

### 2. Choose High-Activity Regions

For more interesting results, choose regions with known emissions:
- **Permian Basin** (USA): Major oil/gas production
- **Jamnagar Refinery** (India): World's largest refinery
- **North Sea** (Europe): Offshore oil/gas

### 3. Adjust Sensitivity

Edit `config.yaml` to change anomaly detection sensitivity:

```yaml
anomaly_detection:
  gmm:
    n_components: 3  # Try 2 for less sensitive, 4 for more sensitive
```

### 4. Export Results

Download high emission events from the dashboard:
1. Go to "Anomalies" tab
2. Click "Download All High Emission Events"
3. Open CSV in Excel or any spreadsheet software

## 📚 Next Steps

### Customize the Analysis
1. Add more weather variables in `config.yaml`
2. Adjust spatial resolution for finer detail
3. Modify visualization styles in `dashboard/app.py`

### Explore the Data
- Open `data/processed/methane_emissions.csv` in Excel
- Use Jupyter notebooks in `notebooks/` folder
- Create custom visualizations

### Add to Your CV/Resume

```
End-to-End Emissions Monitoring & Reporting System
(Python, Streamlit, GMM, ERA5, TROPOMI)

• Developed methane emissions monitoring system combining satellite 
  CH₄ data (TROPOMI) with ERA5 meteorological reanalysis
• Implemented preprocessing pipeline and Gaussian Mixture Models 
  for anomaly classification
• Built interactive Streamlit dashboard for visual risk assessment
• Demonstrated inverse modeling and environmental monitoring for 
  industrial compliance
```

## 🆘 Need Help?

1. Check the main README.md for detailed documentation
2. Review code comments in each module
3. Look at example outputs in `data/results/`
4. Check the issues on GitHub (if applicable)

## ✅ Success Checklist

- [ ] Dependencies installed
- [ ] Credentials configured
- [ ] Pipeline runs successfully
- [ ] Dashboard launches
- [ ] Can view anomaly reports
- [ ] Results make sense for your region

**If all checked, congratulations! Your system is ready!** 🎉

---

**Estimated Total Time:** 10-15 minutes (including account registration)
**Difficulty Level:** Beginner-friendly with clear instructions
