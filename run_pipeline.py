#!/usr/bin/env python3
"""
Main Pipeline Runner for Methane Emissions Monitoring System

This script orchestrates the entire pipeline:
1. Downloads satellite methane data
2. Downloads weather data
3. Processes and aligns datasets
4. Performs anomaly detection
5. Generates reports and visualizations

Usage:
    python run_pipeline.py [--config config.yaml] [--skip-download] [--skip-analysis]
"""

import os
import sys
import yaml
import logging
import argparse
from pathlib import Path
from datetime import datetime
import warnings

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from data_collection.download_methane import MethaneDownloader
from data_collection.download_weather import WeatherDownloader
from data_processing.preprocess_data import DataPreprocessor
from analysis.anomaly_detection import AnomalyDetector


def setup_logging(config):
    """Configure logging based on config settings"""
    log_config = config.get('logging', {})
    log_level = getattr(logging, log_config.get('level', 'INFO'))
    log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Create logs directory if needed
    if log_config.get('save_to_file', True):
        log_dir = Path(config['paths']['logs'])
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / 'pipeline.log'
        
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
    else:
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[logging.StreamHandler(sys.stdout)]
        )
    
    return logging.getLogger(__name__)


def create_directory_structure(config):
    """Create necessary directories for the pipeline"""
    paths = config['paths']
    directories = [
        paths['data_dir'],
        paths['raw_data'],
        paths['processed_data'],
        paths['results'],
        paths['plots'],
        paths['logs']
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    logging.info(f"Created directory structure: {', '.join(directories)}")


def load_config(config_path):
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        logging.error(f"Config file not found: {config_path}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logging.error(f"Error parsing config file: {e}")
        sys.exit(1)


def validate_config(config):
    """Validate critical configuration parameters"""
    required_fields = ['region', 'timeframe', 'data_sources', 'paths']
    
    for field in required_fields:
        if field not in config:
            raise ValueError(f"Missing required config field: {field}")
    
    # Check credentials
    if config['credentials']['copernicus']['username'] == 'YOUR_USERNAME':
        logging.warning(
            "⚠️  Copernicus credentials not configured! "
            "Please update config.yaml with your credentials from https://dataspace.copernicus.eu/"
        )
    
    # Validate region bbox
    bbox = config['region']['bbox']
    if len(bbox) != 4:
        raise ValueError("Region bbox must have 4 values: [lon_min, lat_min, lon_max, lat_max]")
    
    if bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
        raise ValueError("Invalid bbox: min values must be less than max values")
    
    logging.info("Configuration validated successfully")


def run_data_collection(config, logger, skip_download=False):
    """Step 1 & 2: Download satellite and weather data"""
    if skip_download:
        logger.info("Skipping data download (using existing data)")
        return True
    
    logger.info("=" * 80)
    logger.info("STEP 1: Downloading Satellite Methane Data (TROPOMI)")
    logger.info("=" * 80)
    
    try:
        methane_downloader = MethaneDownloader(config)
        methane_files = methane_downloader.download()
        logger.info(f"Downloaded {len(methane_files)} methane data files")
    except Exception as e:
        logger.error(f"Failed to download methane data: {e}")
        logger.info("Tip: Check your Copernicus credentials in config.yaml")
        return False
    
    logger.info("=" * 80)
    logger.info("STEP 2: Downloading Weather Data (ERA5)")
    logger.info("=" * 80)
    
    try:
        weather_downloader = WeatherDownloader(config)
        weather_files = weather_downloader.download()
        logger.info(f"Downloaded {len(weather_files)} weather data files")
    except Exception as e:
        logger.error(f"Failed to download weather data: {e}")
        logger.info("Tip: Ensure ~/.cdsapirc is configured with your CDS API key")
        return False
    
    return True


def run_data_processing(config, logger):
    """Step 3: Process and align datasets"""
    logger.info("=" * 80)
    logger.info("STEP 3: Processing and Aligning Data")
    logger.info("=" * 80)
    
    try:
        preprocessor = DataPreprocessor(config)
        processed_file = preprocessor.process()
        logger.info(f"Data processed and saved to: {processed_file}")
        return processed_file
    except Exception as e:
        logger.error(f"Failed to process data: {e}")
        return None


def run_anomaly_detection(config, logger, processed_file, skip_analysis=False):
    """Step 4: Detect anomalies using GMM"""
    if skip_analysis:
        logger.info("Skipping anomaly detection")
        return True
    
    logger.info("=" * 80)
    logger.info("STEP 4: Anomaly Detection (Gaussian Mixture Model)")
    logger.info("=" * 80)
    
    try:
        detector = AnomalyDetector(config)
        results = detector.detect(processed_file)
        
        # Display summary
        logger.info("\n" + "=" * 80)
        logger.info("RESULTS SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Region: {config['region']['name']}")
        logger.info(f"Period: {config['timeframe']['start_date']} to {config['timeframe']['end_date']}")
        logger.info(f"\nTotal Observations: {results['total_observations']:,}")
        logger.info(f"Normal Emissions: {results['normal_count']:,} ({results['normal_pct']:.1f}%)")
        logger.info(f"Moderate Anomalies: {results['moderate_count']:,} ({results['moderate_pct']:.1f}%)")
        logger.info(f"High Anomalies: {results['high_count']:,} ({results['high_pct']:.1f}%)")
        logger.info(f"\nPeak Emission: {results['peak_concentration']:.0f} ppb on {results['peak_date']}")
        logger.info(f"Average Concentration: {results['mean_concentration']:.0f} ppb")
        logger.info(f"Baseline: {results['baseline']:.0f} ppb")
        logger.info("=" * 80)
        
        return True
    except Exception as e:
        logger.error(f"Failed to detect anomalies: {e}")
        return False


def generate_final_report(config, logger):
    """Generate final summary report"""
    logger.info("\n" + "=" * 80)
    logger.info("PIPELINE COMPLETED SUCCESSFULLY!")
    logger.info("=" * 80)
    
    logger.info("\nOutput Files:")
    logger.info(f"   • Processed Data: {config['paths']['processed_data']}/methane_emissions.csv")
    logger.info(f"   • Anomaly Report: {config['paths']['results']}/anomaly_report.csv")
    logger.info(f"   • Summary Stats: {config['paths']['results']}/emission_summary.json")
    logger.info(f"   • Visualizations: {config['paths']['plots']}/")
    
    logger.info("\nNext Steps:")
    logger.info("   1. Review the anomaly report in data/results/")
    logger.info("   2. Launch the dashboard: streamlit run dashboard/app.py")
    logger.info("   3. Explore visualizations in data/results/plots/")
    
    logger.info("\n" + "=" * 80)


def main():
    """Main pipeline execution"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Run Methane Emissions Monitoring Pipeline')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    parser.add_argument('--skip-download', action='store_true', help='Skip data download step')
    parser.add_argument('--skip-analysis', action='store_true', help='Skip analysis step')
    parser.add_argument('--version', action='version', version='Methane Pipeline v1.0')
    args = parser.parse_args()
    
    # Load configuration
    print("\n" + "=" * 80)
    print("METHANE EMISSIONS MONITORING PIPELINE")
    print("=" * 80 + "\n")
    
    config = load_config(args.config)
    
    # Setup logging
    logger = setup_logging(config)
    logger.info(f"Starting pipeline at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Configuration loaded from: {args.config}")
    
    try:
        # Validate configuration
        validate_config(config)
        
        # Create directory structure
        create_directory_structure(config)
        
        # Run pipeline steps
        success = run_data_collection(config, logger, args.skip_download)
        if not success and not args.skip_download:
            logger.error("Pipeline failed at data collection stage")
            sys.exit(1)
        
        processed_file = run_data_processing(config, logger)
        if not processed_file:
            logger.error("Pipeline failed at data processing stage")
            sys.exit(1)
        
        success = run_anomaly_detection(config, logger, processed_file, args.skip_analysis)
        if not success and not args.skip_analysis:
            logger.error("Pipeline failed at anomaly detection stage")
            sys.exit(1)
        
        # Generate final report
        generate_final_report(config, logger)
        
        logger.info(f"Pipeline completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except KeyboardInterrupt:
        logger.warning("\nPipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Pipeline failed with error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
