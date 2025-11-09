# Methane Emissions Monitoring & Reporting System

A complete end-to-end pipeline for monitoring methane emissions using satellite data (TROPOMI Sentinel-5P) and meteorological data (ERA5), with anomaly detection using Gaussian Mixture Models and interactive visualization via Streamlit.

## 🎯 Project Overview

This system:
- Downloads satellite-based methane concentration data
- Retrieves weather data (wind speed/direction, temperature)
- Combines datasets to estimate emission patterns
- Detects abnormal emissions using GMM clustering
- Visualizes results on an interactive dashboard

## 📋 Prerequisites

- Python 3.8 or higher
- Free accounts for:
  - Copernicus Data Space (for Sentinel-5P data)
  - Copernicus Climate Data Store (for ERA5 weather data)

## 🚀 Quick Start

### Step 1: Clone and Setup Environment

```bash
# Navigate to project directory
cd methane-monitoring-pipeline

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Register for Data Access

#### A) Copernicus Data Space (for methane data)
1. Go to https://dataspace.copernicus.eu/
2. Click "Register" and create a free account
3. Save your username and password

#### B) Climate Data Store (for weather data)
1. Go to https://cds.climate.copernicus.eu/
2. Register for free account
3. Get your API key from: https://cds.climate.copernicus.eu/api-how-to
4. Create file `~/.cdsapirc` with:
```
url: https://cds.climate.copernicus.eu/api/v2
key: YOUR_UID:YOUR_API_KEY
```

### Step 3: Configure Settings

Edit `config.yaml` to set your region and time period:

```yaml
region:
  name: "Permian Basin"
  bbox: [-104.5, 31.0, -102.5, 32.5]  # [lon_min, lat_min, lon_max, lat_max]
  
timeframe:
  start_date: "2024-08-01"
  end_date: "2024-09-30"
```

### Step 4: Run the Pipeline

```bash
# Run complete pipeline
python run_pipeline.py

# Or run steps individually:
python src/data_collection/download_methane.py
python src/data_collection/download_weather.py
python src/data_processing/preprocess_data.py
python src/analysis/anomaly_detection.py
```

### Step 5: Launch Dashboard

```bash
streamlit run dashboard/app.py
```

Dashboard will open at http://localhost:8501

## 📁 Project Structure

```
methane-monitoring-pipeline/
│
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── config.yaml                        # Configuration settings
├── run_pipeline.py                    # Main pipeline runner
│
├── src/
│   ├── data_collection/
│   │   ├── download_methane.py       # Download TROPOMI CH4 data
│   │   ├── download_weather.py       # Download ERA5 weather data
│   │   └── utils.py                  # Helper functions
│   │
│   ├── data_processing/
│   │   ├── preprocess_data.py        # Clean and align datasets
│   │   └── spatial_join.py           # Combine spatial data
│   │
│   └── analysis/
│       ├── anomaly_detection.py      # GMM clustering for anomalies
│       └── emission_estimation.py    # Emission flux calculations
│
├── dashboard/
│   ├── app.py                         # Streamlit dashboard
│   └── components/
│       ├── overview.py                # Summary statistics
│       ├── timeseries.py              # Time series plots
│       └── maps.py                    # Interactive maps
│
├── data/                              # Data directory (created automatically)
│   ├── raw/                           # Downloaded raw data
│   ├── processed/                     # Processed datasets
│   └── results/                       # Analysis results
│
├── notebooks/                         # Jupyter notebooks for exploration
│   └── exploratory_analysis.ipynb
│
└── tests/                             # Unit tests
    └── test_pipeline.py
```

## 🔧 Configuration Options

### Available Regions (Pre-configured)

Edit `config.yaml` and choose from:

**A) Permian Basin (USA)**
```yaml
region:
  name: "Permian Basin"
  bbox: [-104.5, 31.0, -102.5, 32.5]
```

**B) Jamnagar Refinery (India)**
```yaml
region:
  name: "Jamnagar Refinery"
  bbox: [69.5, 22.2, 70.5, 22.8]
```

**C) KG Basin (India)**
```yaml
region:
  name: "KG Basin"
  bbox: [81.5, 16.0, 82.5, 17.0]
```

**D) Mumbai Offshore (India)**
```yaml
region:
  name: "Mumbai Offshore"
  bbox: [71.5, 18.5, 73.0, 20.0]
```

## 📊 Output Files

After running the pipeline, you'll have:

1. **data/processed/methane_emissions.csv** - Main processed dataset
2. **data/results/anomaly_report.csv** - Detected anomalies
3. **data/results/emission_summary.json** - Statistical summary
4. **data/results/plots/** - Generated visualizations

## 🧪 Example Output

```
Methane Monitoring Results:
============================
Region: Permian Basin
Period: 2024-08-01 to 2024-09-30

Total Observations: 1,847
Normal Emissions: 1,654 (89.5%)
Moderate Anomalies: 156 (8.4%)
High Anomalies: 37 (2.0%)

Peak Emission Day: 2024-08-15 (2,847 ppb)
Average Concentration: 1,892 ppb
Baseline: 1,850 ppb
```

## 🎓 For Your CV/Resume

```
End-to-End Emissions Monitoring & Reporting System
(Python, Streamlit, GMM, ERA5, TROPOMI)

Developed a methane emissions monitoring system combining satellite 
CH₄ concentration data (TROPOMI) with ERA5 meteorological reanalysis. 
Implemented a preprocessing and data alignment workflow, applied 
Gaussian Mixture Models to classify emission intensity states, and 
built an interactive Streamlit dashboard for visual risk assessment. 
Demonstrated concepts in inverse modeling, clustering-based anomaly 
detection, and environmental monitoring relevant to industrial 
safety compliance.
```

## 🐛 Troubleshooting

### Issue: "sentinelsat authentication failed"
**Solution:** Verify your Copernicus credentials at https://dataspace.copernicus.eu/

### Issue: "cdsapi request failed"
**Solution:** Check your `~/.cdsapirc` file has correct API key

### Issue: "No data found for region"
**Solution:** Try expanding the bounding box or different time period

### Issue: "Memory error during processing"
**Solution:** Reduce time window in config.yaml or process in smaller chunks

## 📚 Additional Resources

- TROPOMI Documentation: https://sentinel.esa.int/web/sentinel/missions/sentinel-5p
- ERA5 Documentation: https://confluence.ecmwf.int/display/CKB/ERA5
- Streamlit Docs: https://docs.streamlit.io/
- Gaussian Mixture Models: https://scikit-learn.org/stable/modules/mixture.html

## 📝 License

This project is for educational and research purposes. Satellite data is provided 
by ESA Copernicus program under their terms of use.

## 🤝 Contributing

Feel free to submit issues or pull requests to improve this pipeline!

## 📧 Support

For questions about the pipeline, check the documentation or raise an issue on GitHub.
