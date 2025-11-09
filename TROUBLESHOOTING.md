# Troubleshooting Guide

Common issues and solutions for the Methane Emissions Monitoring Pipeline.

## Installation Issues

### Problem: `pip install` fails with dependency errors

**Solution:**
```bash
# Upgrade pip first
pip install --upgrade pip

# Try installing problematic packages individually
pip install numpy pandas
pip install scikit-learn
pip install streamlit

# Then install the rest
pip install -r requirements.txt
```

### Problem: `sentinelsat` installation fails

**Solution:**
```bash
# Install system dependencies first (Ubuntu/Debian)
sudo apt-get install libgeos-dev

# Or use conda
conda install -c conda-forge sentinelsat
```

## Data Download Issues

### Problem: "Authentication failed" for Copernicus

**Symptoms:**
```
Error: 401 Unauthorized
```

**Solutions:**
1. Verify credentials in `config.yaml`
2. Check if your account is active at https://dataspace.copernicus.eu/
3. Try logging in to the website first
4. Ensure no spaces in username/password in config file

**Test your credentials:**
```python
from sentinelsat import SentinelAPI

api = SentinelAPI('your_username', 'your_password', 
                  'https://catalogue.dataspace.copernicus.eu/odata/v1')
print("✓ Authentication successful!")
```

### Problem: "No products found" for region

**Symptoms:**
```
Found 0 products
```

**Solutions:**
1. **Expand the bounding box** - Sentinel-5P has coarse spatial resolution
   ```yaml
   # Try a larger area
   bbox: [-105.0, 30.5, -102.0, 32.5]  # Larger than original
   ```

2. **Try a different time period** - Some dates may have no coverage
   ```yaml
   timeframe:
     start_date: "2024-07-01"
     end_date: "2024-08-31"
   ```

3. **Use a region with known coverage** - Try Permian Basin first
   ```yaml
   region:
     name: "Permian Basin"
     bbox: [-104.5, 31.0, -102.5, 32.5]
   ```

4. **Check data availability** manually at:
   https://browser.dataspace.copernicus.eu/

### Problem: CDS API authentication fails

**Symptoms:**
```
Error: Invalid API key
CDSAPI Request failed
```

**Solutions:**
1. **Check ~/.cdsapirc file:**
   ```bash
   cat ~/.cdsapirc
   ```
   
   Should contain:
   ```
   url: https://cds.climate.copernicus.eu/api/v2
   key: YOUR_UID:YOUR_API_KEY
   ```

2. **Get correct API key:**
   - Go to: https://cds.climate.copernicus.eu/api-how-to
   - Copy the UID and API key (format: 12345:abcd1234-...)
   
3. **Accept Terms of Use:**
   - Visit: https://cds.climate.copernicus.eu/cdsapp#!/dataset/reanalysis-era5-single-levels
   - Accept terms before API will work

4. **Test the connection:**
   ```python
   import cdsapi
   c = cdsapi.Client()
   print("✓ CDS API connection successful!")
   ```

### Problem: Download is very slow

**Solutions:**
1. **Reduce time window:**
   ```yaml
   timeframe:
     start_date: "2024-08-01"
     end_date: "2024-08-15"  # Just 2 weeks
   ```

2. **Reduce spatial extent:**
   ```yaml
   region:
     bbox: [-104.0, 31.5, -103.0, 32.0]  # Smaller area
   ```

3. **Use sample data for testing:**
   ```bash
   python run_pipeline.py --skip-download
   ```

## Processing Issues

### Problem: "Memory Error" during processing

**Symptoms:**
```
MemoryError: Unable to allocate array
```

**Solutions:**
1. **Reduce data size:**
   ```yaml
   timeframe:
     start_date: "2024-08-01"
     end_date: "2024-08-15"
   ```

2. **Increase chunk size:**
   ```yaml
   performance:
     chunk_size: 500  # Smaller chunks
     memory_limit: 4  # Lower limit
   ```

3. **Process in batches** - modify the preprocessing script to process data in smaller time windows

### Problem: NetCDF file cannot be opened

**Symptoms:**
```
Error: NetCDF: Unknown file format
```

**Solutions:**
1. **Check if file is corrupted:**
   ```bash
   ls -lh data/raw/methane/*.nc
   # Files should be > 1MB
   ```

2. **Re-download the file**

3. **Install correct NetCDF library:**
   ```bash
   pip install --upgrade netCDF4
   ```

### Problem: "No methane variable found in dataset"

**Solution:**
The variable names in Sentinel-5P files can vary. Edit `src/data_processing/preprocess_data.py` and add your variable name:

```python
def _find_methane_variable(self, dataset):
    possible_names = [
        'CH4', 'ch4', 'methane', 'CH4_column',
        'YOUR_VARIABLE_NAME_HERE'  # Add here
    ]
```

## Analysis Issues

### Problem: GMM doesn't detect any anomalies

**Symptoms:**
```
High Anomalies: 0 (0.0%)
```

**Solutions:**
1. **Region has low emissions** - This is normal for some areas

2. **Adjust number of clusters:**
   ```yaml
   anomaly_detection:
     gmm:
       n_components: 2  # Try 2 instead of 3
   ```

3. **Use a region with known emissions:**
   - Permian Basin (USA)
   - Jamnagar Refinery (India)
   - North Sea (Europe)

### Problem: All data classified as "High"

**Solution:**
Check your data - there may be an issue with units or scaling:

```python
import pandas as pd
df = pd.read_csv('data/processed/methane_emissions.csv')
print(df['CH4_concentration'].describe())
```

Expected range: 1800-2000 ppb for normal atmospheric CH4

## Dashboard Issues

### Problem: Dashboard won't start

**Symptoms:**
```
streamlit: command not found
```

**Solution:**
```bash
# Ensure streamlit is installed
pip install streamlit

# Or reinstall
pip install --upgrade --force-reinstall streamlit
```

### Problem: "Data file not found" in dashboard

**Solution:**
1. **Run the pipeline first:**
   ```bash
   python run_pipeline.py
   ```

2. **Check if data exists:**
   ```bash
   ls -l data/results/methane_emissions_classified.csv
   ls -l data/processed/methane_emissions.csv
   ```

3. **Use absolute paths** - Edit `dashboard/app.py`:
   ```python
   data_path = Path(__file__).parent.parent / 'data/results/methane_emissions_classified.csv'
   ```

### Problem: Plots not displaying in dashboard

**Solutions:**
1. **Clear Streamlit cache:**
   ```bash
   streamlit cache clear
   ```

2. **Check if plotly is installed:**
   ```bash
   pip install --upgrade plotly
   ```

3. **Restart the dashboard:**
   - Press Ctrl+C to stop
   - Run `streamlit run dashboard/app.py` again

### Problem: Dashboard is slow

**Solutions:**
1. **Reduce data size** - Filter in sidebar
2. **Use date range filter** - Select smaller time window
3. **Close other browser tabs**
4. **Increase Streamlit server memory:**
   ```bash
   streamlit run dashboard/app.py --server.maxMessageSize 500
   ```

## General Issues

### Problem: "Module not found" errors

**Solutions:**
1. **Check if virtual environment is activated:**
   ```bash
   # Should show (venv) in prompt
   which python
   ```

2. **Install missing module:**
   ```bash
   pip install <module_name>
   ```

3. **Reinstall all dependencies:**
   ```bash
   pip install -r requirements.txt --force-reinstall
   ```

### Problem: Code modifications not taking effect

**Solutions:**
1. **Restart the dashboard** if running
2. **Clear Python cache:**
   ```bash
   find . -type d -name __pycache__ -exec rm -rf {} +
   ```

### Problem: Permission denied errors

**Solutions:**
1. **Check file permissions:**
   ```bash
   chmod +x setup.sh
   chmod +x run_pipeline.py
   ```

2. **Run with proper permissions:**
   ```bash
   # Don't use sudo unless necessary
   python run_pipeline.py
   ```

## Still Having Issues?

### Check Logs
```bash
cat logs/pipeline.log
```

### Enable Debug Logging
Edit `config.yaml`:
```yaml
logging:
  level: "DEBUG"  # Instead of INFO
```

### Test Individual Components

**Test data download:**
```bash
python src/data_collection/download_methane.py
```

**Test preprocessing:**
```bash
python src/data_processing/preprocess_data.py
```

**Test anomaly detection:**
```bash
python src/analysis/anomaly_detection.py
```

### Verify Installation
```bash
python -c "import pandas, numpy, sklearn, streamlit; print('✓ All packages installed')"
```

### Check Python Version
```bash
python --version
# Should be 3.8 or higher
```

### System Requirements

**Minimum:**
- Python 3.8+
- 4 GB RAM
- 2 GB free disk space

**Recommended:**
- Python 3.9+
- 8 GB RAM
- 5 GB free disk space
- Internet connection for data download

## Quick Test

Run this to verify everything is working:

```bash
# Quick test with sample data
python run_pipeline.py --skip-download

# Should complete in < 1 minute
# If this works, the issue is with data download
```

## Contact / Support

If you're still stuck:
1. Check the README.md for detailed instructions
2. Review the QUICKSTART.md guide
3. Look at example outputs in `data/results/`
4. Review the code comments in each module

## Tips for Success

✓ Start with the default Permian Basin region
✓ Use a short time period (1-2 months) for testing
✓ Test with `--skip-download` first
✓ Check logs for specific error messages
✓ Ensure credentials are properly configured
✓ Accept all Terms of Use for data services
✓ Use the latest version of all packages
