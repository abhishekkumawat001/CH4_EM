"""
Weather Data Downloader - ERA5 Reanalysis

Downloads meteorological data from Copernicus Climate Data Store.
"""

import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
import cdsapi
import json

logger = logging.getLogger(__name__)


class WeatherDownloader:
    """Download ERA5 reanalysis weather data"""
    
    def __init__(self, config):
        """
        Initialize downloader with configuration
        
        Args:
            config: Configuration dictionary from YAML
        """
        self.config = config
        self.region = config['region']
        self.timeframe = config['timeframe']
        self.weather_config = config['data_sources']['weather']
        self.output_dir = Path(config['paths']['raw_data']) / 'weather'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize CDS API client
        self.client = None
    
    def _connect(self):
        """Establish connection to Climate Data Store"""
        try:
            logger.info("Connecting to Copernicus Climate Data Store...")
            
            # Check if .cdsapirc exists
            cdsapirc_path = Path.home() / '.cdsapirc'
            if not cdsapirc_path.exists():
                logger.error(f".cdsapirc file not found at: {cdsapirc_path}")
                raise FileNotFoundError(f".cdsapirc not found at {cdsapirc_path}")
            else:
                logger.info(f"Found .cdsapirc at: {cdsapirc_path}")
            
            # This will use credentials from ~/.cdsapirc
            self.client = cdsapi.Client()
            
            logger.info("Successfully connected to CDS")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to CDS: {e}")
            logger.error(f"Exception type: {type(e).__name__}")
            logger.info(
                "Please configure ~/.cdsapirc with your API credentials.\n"
                "Get your key from: https://cds.climate.copernicus.eu/api-how-to\n"
                "File format:\n"
                "  url: https://cds.climate.copernicus.eu/api/v2\n"
                "  key: YOUR_UID:YOUR_API_KEY"
            )
            raise
    
    def _parse_date_range(self):
        """Parse start and end dates into year, month, day lists"""
        start = datetime.strptime(self.timeframe['start_date'], '%Y-%m-%d')
        end = datetime.strptime(self.timeframe['end_date'], '%Y-%m-%d')
        
        # Get unique years and months
        years = list(set([start.year, end.year]))
        
        # Get all months in range
        current = start
        months = set()
        while current <= end:
            months.add(current.month)
            current += timedelta(days=32)
            current = current.replace(day=1)
        
        # Get all days
        days = [f"{d:02d}" for d in range(1, 32)]  # ERA5 handles invalid days
        
        return {
            'years': [str(y) for y in years],
            'months': [f"{m:02d}" for m in sorted(months)],
            'days': days
        }
    
    def _get_request_params(self):
        """Construct ERA5 request parameters"""
        date_params = self._parse_date_range()
        bbox = self.region['bbox']
        
        # ERA5 bbox format: [lat_max, lon_min, lat_min, lon_max]
        era5_area = [bbox[3], bbox[0], bbox[1], bbox[2]]
        
        params = {
            'product_type': 'reanalysis',
            'format': 'netcdf',
            'variable': self.weather_config['variables'],
            'year': date_params['years'],
            'month': date_params['months'],
            'day': date_params['days'],
            'time': [f"{h:02d}:00" for h in range(0, 24, 6)],  # Every 6 hours
            'area': era5_area  # [lat_max, lon_min, lat_min, lon_max]
        }
        
        logger.info(f"Request parameters: {json.dumps(params, indent=2)}")
        
        return params
    
    def _download_era5_data(self):
        """Download ERA5 reanalysis data"""
        if not self.client:
            self._connect()
        
        params = self._get_request_params()
        output_file = self.output_dir / f"era5_weather_{self.region['name'].replace(' ', '_')}.nc"
        
        logger.info("Submitting ERA5 data request...")
        logger.info("This may take several minutes depending on data volume...")
        
        try:
            self.client.retrieve(
                'reanalysis-era5-single-levels',
                params,
                str(output_file)
            )
            
            logger.info(f"Downloaded weather data to: {output_file}")
            
            # Check file size
            file_size_mb = output_file.stat().st_size / (1024 * 1024)
            logger.info(f"File size: {file_size_mb:.2f} MB")
            
            return [str(output_file)]
            
        except Exception as e:
            logger.error(f"Error downloading ERA5 data: {e}")
            raise
    
    def _save_metadata(self, downloaded_files):
        """Save download metadata"""
        metadata_file = self.output_dir / 'download_metadata.json'
        
        metadata = {
            'region': self.region,
            'timeframe': self.timeframe,
            'variables': self.weather_config['variables'],
            'downloaded_files': downloaded_files,
            'download_timestamp': datetime.now().isoformat()
        }
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Saved metadata to {metadata_file}")
    
    def download(self):
        """
        Main download method
        
        Returns:
            List of downloaded file paths
        """
        logger.info("=" * 60)
        logger.info("Starting Weather Data Download (ERA5)")
        logger.info("=" * 60)
        
        try:
            # Connect to CDS
            self._connect()
            
            # Download data
            downloaded_files = self._download_era5_data()
            
            # Save metadata
            self._save_metadata(downloaded_files)
            
            logger.info("=" * 60)
            logger.info(f"Weather data download complete: {len(downloaded_files)} files")
            logger.info("=" * 60)
            
            return downloaded_files
            
        except Exception as e:
            logger.error(f"Weather download failed: {e}")
            logger.error(f"Exception type: {type(e).__name__}")
            logger.error(f"Exception details: {str(e)}")
            
            # Create a placeholder file to allow pipeline to continue
            placeholder_file = self.output_dir / 'download_failed.txt'
            placeholder_file.write_text(
                f"ERA5 download failed:\n{str(e)}\n\n"
                f"Exception type: {type(e).__name__}\n\n"
                f"Please check:\n"
                f"1. ~/.cdsapirc is configured correctly\n"
                f"2. Your CDS API key is valid\n"
                f"3. You have accepted the ERA5 terms of use at:\n"
                f"   https://cds.climate.copernicus.eu/cdsapp#!/dataset/reanalysis-era5-single-levels"
            )
            
            logger.warning("Returning placeholder file - pipeline will continue with sample data")
            return [str(placeholder_file)]


class WeatherDownloaderSimplified:
    """
    Simplified weather downloader for testing
    Uses sample/dummy data if ERA5 is not available
    """
    
    def __init__(self, config):
        self.config = config
        self.output_dir = Path(config['paths']['raw_data']) / 'weather'
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def download(self):
        """Generate sample weather data"""
        import numpy as np
        import pandas as pd
        from datetime import datetime, timedelta
        
        logger.warning("Using simplified weather downloader with sample data")
        
        # Generate sample data
        start_date = datetime.strptime(self.config['timeframe']['start_date'], '%Y-%m-%d')
        end_date = datetime.strptime(self.config['timeframe']['end_date'], '%Y-%m-%d')
        
        dates = pd.date_range(start_date, end_date, freq='6H')
        
        # Sample weather data
        data = {
            'time': dates,
            'u10': np.random.randn(len(dates)) * 5 + 3,  # Wind U component
            'v10': np.random.randn(len(dates)) * 5 + 2,  # Wind V component
            't2m': np.random.randn(len(dates)) * 5 + 288,  # Temperature (K)
            'sp': np.random.randn(len(dates)) * 100 + 101325  # Surface pressure (Pa)
        }
        
        df = pd.DataFrame(data)
        
        output_file = self.output_dir / 'sample_weather.csv'
        df.to_csv(output_file, index=False)
        
        logger.info(f"Generated sample weather data: {output_file}")
        
        return [str(output_file)]


if __name__ == "__main__":
    # Test the downloader
    import yaml
    
    logging.basicConfig(level=logging.INFO)
    
    with open('../../config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    downloader = WeatherDownloader(config)
    files = downloader.download()
    
    print(f"\nDownloaded {len(files)} files:")
    for f in files:
        print(f"  - {f}")
