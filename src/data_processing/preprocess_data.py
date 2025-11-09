"""
Data Preprocessing Module

Processes and aligns methane and weather datasets.
"""

import os
import logging
from pathlib import Path
import pandas as pd
import numpy as np
import xarray as xr
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Preprocess and align methane and weather data"""
    
    def __init__(self, config):
        """
        Initialize preprocessor with configuration
        
        Args:
            config: Configuration dictionary from YAML
        """
        self.config = config
        self.raw_data_dir = Path(config['paths']['raw_data'])
        self.processed_data_dir = Path(config['paths']['processed_data'])
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
        
        self.processing_config = config['processing']
    
    def _load_methane_data(self):
        """Load and process methane data from NetCDF files"""
        logger.info("Loading methane data...")
        
        methane_dir = self.raw_data_dir / 'methane'
        nc_files = list(methane_dir.glob('*.nc'))
        
        if len(nc_files) == 0:
            logger.warning("No NetCDF files found - generating sample data")
            return self._generate_sample_methane_data()
        
        all_data = []
        
        for nc_file in nc_files:
            try:
                logger.info(f"Processing: {nc_file.name}")
                
                # Load NetCDF file
                ds = xr.open_dataset(nc_file)
                
                # Extract methane data
                # Variable names may vary - common ones:
                # 'CH4', 'methane_mixing_ratio', 'ch4_column'
                ch4_var = self._find_methane_variable(ds)
                
                if ch4_var is None:
                    logger.warning(f"Could not find methane variable in {nc_file.name}")
                    continue
                
                # Convert to DataFrame
                df = ds[ch4_var].to_dataframe().reset_index()
                
                # Apply quality filtering if available
                if 'qa_value' in ds.variables:
                    qa_threshold = self.processing_config['quality_threshold']
                    df = df[ds['qa_value'].values > qa_threshold]
                
                all_data.append(df)
                
            except Exception as e:
                logger.error(f"Error processing {nc_file.name}: {e}")
                continue
        
        if len(all_data) == 0:
            logger.warning("No valid data extracted - generating sample data")
            return self._generate_sample_methane_data()
        
        # Combine all data
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"Loaded {len(combined_df)} methane observations")
        
        return combined_df
    
    def _find_methane_variable(self, dataset):
        """Find the methane variable name in the dataset"""
        possible_names = [
            'CH4', 'ch4', 'methane', 'CH4_column',
            'methane_mixing_ratio', 'ch4_mixing_ratio',
            'CH4_column_volume_mixing_ratio_dry_air'
        ]
        
        for var_name in dataset.variables:
            if any(name in var_name.lower() for name in ['ch4', 'methane']):
                return var_name
        
        return None
    
    def _load_weather_data(self):
        """Load and process weather data"""
        logger.info("Loading weather data...")
        
        weather_dir = self.raw_data_dir / 'weather'
        nc_files = list(weather_dir.glob('*.nc'))
        csv_files = list(weather_dir.glob('*.csv'))
        
        if len(nc_files) > 0:
            # Process NetCDF
            weather_file = nc_files[0]
            logger.info(f"Processing: {weather_file.name}")
            
            ds = xr.open_dataset(weather_file)
            
            # Find the time variable (could be 'time' or 'valid_time')
            time_var = 'time' if 'time' in ds.variables else 'valid_time'
            time_values = ds[time_var].values
            
            # Extract variables (average over spatial dimensions if needed)
            def extract_var(var_name, default_value=0):
                if var_name not in ds.variables:
                    return np.full(len(time_values), default_value)
                var_data = ds[var_name].values
                # If multi-dimensional, take mean over spatial dims
                while var_data.ndim > 1:
                    var_data = var_data.mean(axis=-1)
                return var_data
            
            # Extract variables
            data = {
                'time': time_values,
                'u10': extract_var('u10', 0),
                'v10': extract_var('v10', 0),
                't2m': extract_var('t2m', 288),
                'sp': extract_var('sp', 101325)
            }
            
            df = pd.DataFrame(data)
            
        elif len(csv_files) > 0:
            # Load CSV (sample data)
            weather_file = csv_files[0]
            logger.info(f"Loading: {weather_file.name}")
            df = pd.read_csv(weather_file)
            df['time'] = pd.to_datetime(df['time'])
        else:
            logger.warning("No weather files found - generating sample data")
            return self._generate_sample_weather_data()
        
        # Calculate wind speed and direction
        df['wind_speed'] = np.sqrt(df['u10']**2 + df['v10']**2)
        df['wind_direction'] = np.arctan2(df['v10'], df['u10']) * 180 / np.pi
        
        # Convert temperature to Celsius if in Kelvin
        if df['t2m'].mean() > 100:
            df['temperature'] = df['t2m'] - 273.15
        else:
            df['temperature'] = df['t2m']
        
        logger.info(f"Loaded {len(df)} weather observations")
        
        return df
    
    def _generate_sample_methane_data(self):
        """Generate sample methane data for testing"""
        logger.info("Generating sample methane data...")
        
        start_date = pd.to_datetime(self.config['timeframe']['start_date'])
        end_date = pd.to_datetime(self.config['timeframe']['end_date'])
        
        dates = pd.date_range(start_date, end_date, freq='D')
        bbox = self.config['region']['bbox']
        
        # Generate grid of locations
        n_points = 100
        lons = np.random.uniform(bbox[0], bbox[2], n_points)
        lats = np.random.uniform(bbox[1], bbox[3], n_points)
        
        data = []
        for date in dates:
            for i in range(n_points):
                # Base methane + random variation + occasional spikes
                base_ch4 = 1850  # ppb
                variation = np.random.randn() * 50
                spike = np.random.choice([0, 0, 0, 0, 200], p=[0.7, 0.1, 0.1, 0.05, 0.05])
                
                data.append({
                    'time': date,
                    'latitude': lats[i],
                    'longitude': lons[i],
                    'CH4_concentration': base_ch4 + variation + spike,
                    'qa_value': np.random.uniform(0.5, 1.0)
                })
        
        df = pd.DataFrame(data)
        logger.info(f"Generated {len(df)} sample methane observations")
        
        return df
    
    def _generate_sample_weather_data(self):
        """Generate sample weather data for testing"""
        logger.info("Generating sample weather data...")
        
        start_date = pd.to_datetime(self.config['timeframe']['start_date'])
        end_date = pd.to_datetime(self.config['timeframe']['end_date'])
        
        dates = pd.date_range(start_date, end_date, freq='6H')
        
        data = {
            'time': dates,
            'u10': np.random.randn(len(dates)) * 3 + 2,
            'v10': np.random.randn(len(dates)) * 3 + 1,
            't2m': np.random.randn(len(dates)) * 5 + 288,
            'sp': np.random.randn(len(dates)) * 100 + 101325
        }
        
        df = pd.DataFrame(data)
        
        # Calculate derived variables
        df['wind_speed'] = np.sqrt(df['u10']**2 + df['v10']**2)
        df['wind_direction'] = np.arctan2(df['v10'], df['u10']) * 180 / np.pi
        df['temperature'] = df['t2m'] - 273.15
        
        logger.info(f"Generated {len(df)} sample weather observations")
        
        return df
    
    def _align_datasets(self, methane_df, weather_df):
        """Align methane and weather data temporally"""
        logger.info("Aligning datasets...")
        
        # Ensure time columns are datetime
        methane_df['time'] = pd.to_datetime(methane_df['time'])
        weather_df['time'] = pd.to_datetime(weather_df['time'])
        
        # Aggregate to daily resolution
        if self.processing_config['temporal_aggregation'] == 'daily':
            methane_df['date'] = methane_df['time'].dt.date
            weather_df['date'] = weather_df['time'].dt.date
            
            # Aggregate methane data
            methane_agg = methane_df.groupby('date').agg({
                'CH4_concentration': 'mean',
                'latitude': 'mean',
                'longitude': 'mean',
                'qa_value': 'mean' if 'qa_value' in methane_df.columns else lambda x: 1.0
            }).reset_index()
            
            # Aggregate weather data
            weather_agg = weather_df.groupby('date').agg({
                'wind_speed': 'mean',
                'wind_direction': 'mean',
                'temperature': 'mean',
                'u10': 'mean',
                'v10': 'mean'
            }).reset_index()
            
            # Merge datasets
            combined_df = pd.merge(methane_agg, weather_agg, on='date', how='inner')
            combined_df['time'] = pd.to_datetime(combined_df['date'])
            
        else:
            # Direct merge (for hourly or custom resolution)
            combined_df = pd.merge_asof(
                methane_df.sort_values('time'),
                weather_df.sort_values('time'),
                on='time',
                direction='nearest'
            )
        
        logger.info(f"Aligned dataset contains {len(combined_df)} observations")
        
        return combined_df
    
    def _calculate_derived_metrics(self, df):
        """Calculate additional metrics"""
        logger.info("Calculating derived metrics...")
        
        # Emission flux estimation (simplified)
        # Real formula would need more atmospheric parameters
        df['emission_flux_estimate'] = df['CH4_concentration'] * df['wind_speed']
        
        # Anomaly score (z-score)
        df['ch4_zscore'] = (df['CH4_concentration'] - df['CH4_concentration'].mean()) / df['CH4_concentration'].std()
        
        # Day of week (for temporal patterns)
        df['day_of_week'] = df['time'].dt.dayofweek
        
        # Month
        df['month'] = df['time'].dt.month
        
        return df
    
    def process(self):
        """
        Main processing method
        
        Returns:
            Path to processed data file
        """
        logger.info("=" * 60)
        logger.info("Starting Data Processing")
        logger.info("=" * 60)
        
        # Load data
        methane_df = self._load_methane_data()
        weather_df = self._load_weather_data()
        
        # Align datasets
        combined_df = self._align_datasets(methane_df, weather_df)
        
        # Calculate derived metrics
        combined_df = self._calculate_derived_metrics(combined_df)
        
        # Remove any NaN values
        initial_len = len(combined_df)
        combined_df = combined_df.dropna()
        removed = initial_len - len(combined_df)
        if removed > 0:
            logger.info(f"Removed {removed} rows with missing values")
        
        # Save processed data
        output_file = self.processed_data_dir / 'methane_emissions.csv'
        combined_df.to_csv(output_file, index=False)
        logger.info(f"Saved processed data to: {output_file}")
        
        # Save summary statistics
        summary = {
            'total_observations': len(combined_df),
            'date_range': {
                'start': str(combined_df['time'].min()),
                'end': str(combined_df['time'].max())
            },
            'ch4_statistics': {
                'mean': float(combined_df['CH4_concentration'].mean()),
                'std': float(combined_df['CH4_concentration'].std()),
                'min': float(combined_df['CH4_concentration'].min()),
                'max': float(combined_df['CH4_concentration'].max())
            },
            'weather_statistics': {
                'mean_wind_speed': float(combined_df['wind_speed'].mean()),
                'mean_temperature': float(combined_df['temperature'].mean())
            }
        }
        
        summary_file = self.processed_data_dir / 'processing_summary.json'
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info(f"Saved summary to: {summary_file}")
        logger.info("=" * 60)
        logger.info("Data processing complete")
        logger.info("=" * 60)
        
        return str(output_file)


if __name__ == "__main__":
    # Test the preprocessor
    import yaml
    
    logging.basicConfig(level=logging.INFO)
    
    with open('../../config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    preprocessor = DataPreprocessor(config)
    output_file = preprocessor.process()
    
    print(f"\nProcessed data saved to: {output_file}")
