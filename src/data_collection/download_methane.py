"""
Methane Data Downloader - TROPOMI Sentinel-5P

Downloads satellite methane concentration data from Copernicus Data Space Ecosystem (CDSE).
Uses OAuth2 authentication for the new CDSE API.
"""

import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
from shapely.geometry import box
import json
import requests
from requests.auth import HTTPBasicAuth
import time

logger = logging.getLogger(__name__)


class MethaneDownloader:
    """Download TROPOMI Sentinel-5P methane data using CDSE OAuth2 API"""
    
    # CDSE API endpoints
    TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    CATALOG_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
    DOWNLOAD_URL = "https://zipper.dataspace.copernicus.eu/odata/v1/Products"
    
    def __init__(self, config):
        """
        Initialize downloader with configuration
        
        Args:
            config: Configuration dictionary from YAML
        """
        self.config = config
        self.region = config['region']
        self.timeframe = config['timeframe']
        self.credentials = config['credentials']['copernicus']
        self.output_dir = Path(config['paths']['raw_data']) / 'methane'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # OAuth2 access token
        self.access_token = None
        self.session = requests.Session()
        
    def _get_access_token(self):
        """Get OAuth2 access token using username/password"""
        try:
            logger.info("Obtaining OAuth2 access token...")
            
            data = {
                "client_id": "cdse-public",
                "username": self.credentials['username'],
                "password": self.credentials['password'],
                "grant_type": "password",
            }
            
            response = requests.post(
                self.TOKEN_URL,
                data=data,
                timeout=30
            )
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                self.session.headers.update({
                    'Authorization': f'Bearer {self.access_token}'
                })
                logger.info("Successfully obtained access token")
                return True
            else:
                logger.error(f"Failed to get access token: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error getting access token: {e}")
            return False
    
    def _connect(self):
        """Establish connection to Copernicus Data Space"""
        try:
            logger.info("Connecting to Copernicus Data Space...")
            
            if not self._get_access_token():
                raise Exception("Failed to authenticate with CDSE")
            
            logger.info("Successfully connected to Copernicus Data Space")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Copernicus: {e}")
            logger.info("Please verify your credentials at https://dataspace.copernicus.eu/")
            logger.info("Note: You must register for a FREE account at the above URL")
            raise
    
    def _create_bbox_filter(self):
        """Create OData filter for bounding box"""
        bbox = self.region['bbox']
        # bbox format: [lon_min, lat_min, lon_max, lat_max]
        
        # Create WKT POLYGON for logging
        polygon = box(bbox[0], bbox[1], bbox[2], bbox[3])
        logger.info(f"Search area: {self.region['name']} - {polygon.wkt}")
        
        # OData filter for spatial extent
        # Using "Intersects" relationship with POLYGON
        footprint = f"POLYGON(({bbox[0]} {bbox[1]},{bbox[2]} {bbox[1]},{bbox[2]} {bbox[3]},{bbox[0]} {bbox[3]},{bbox[0]} {bbox[1]}))"
        return footprint
    
    def _query_products(self):
        """Query available methane products using CDSE OData API"""
        if not self.access_token:
            self._connect()
        
        footprint = self._create_bbox_filter()
        
        # Parse dates - CDSE expects ISO 8601 format (YYYY-MM-DDT00:00:00.000Z)
        start_date = self.timeframe['start_date']
        end_date = self.timeframe['end_date']
        
        # Convert to ISO 8601 if needed
        if isinstance(start_date, str) and 'T' not in start_date:
            start_date = f"{start_date}T00:00:00.000Z"
        if isinstance(end_date, str) and 'T' not in end_date:
            end_date = f"{end_date}T23:59:59.999Z"
        
        logger.info(f"Querying products for {start_date} to {end_date}...")
        
        try:
            # Build OData query filter
            # Collection: SENTINEL-5P
            # ProductType: L2__CH4___
            filter_query = (
                f"Collection/Name eq 'SENTINEL-5P' and "
                f"Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/OData.CSC.StringAttribute/Value eq 'L2__CH4___') and "
                f"ContentDate/Start ge {start_date} and ContentDate/Start le {end_date} and "
                f"OData.CSC.Intersects(area=geography'SRID=4326;{footprint}')"
            )
            
            # Query the catalog
            params = {
                "$filter": filter_query,
                "$top": 100,  # Max results
                "$orderby": "ContentDate/Start desc"
            }
            
            response = self.session.get(
                self.CATALOG_URL,
                params=params,
                timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"Query failed: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return []
            
            data = response.json()
            products = data.get('value', [])
            
            logger.info(f"Found {len(products)} products")
            
            if len(products) == 0:
                logger.warning(
                    "No products found. This could mean:\n"
                    "  1. No data available for this region/time period\n"
                    "  2. Try expanding the bounding box\n"
                    "  3. Try a different time period\n"
                    "  4. Sentinel-5P may have limited coverage for your region"
                )
            
            return products
            
        except Exception as e:
            logger.error(f"Error querying products: {e}")
            raise
    
    def _download_products(self, products):
        """Download queried products using CDSE Zipper service"""
        if len(products) == 0:
            logger.warning("No products to download")
            return []
        
        downloaded_files = []
        skipped_files = 0
        new_downloads = 0
        
        try:
            logger.info(f"Starting download of {len(products)} products...")
            
            # Download each product
            for i, product in enumerate(products, 1):
                product_id = product.get('Id')
                product_name = product.get('Name')
                
                if not product_id or not product_name:
                    logger.warning(f"Skipping product with missing ID or name")
                    continue
                
                # Check if file already exists
                file_path = self.output_dir / f"{product_name}.zip"
                
                if file_path.exists():
                    file_size_mb = file_path.stat().st_size / (1024 * 1024)
                    logger.info(f"[{i}/{len(products)}] Already downloaded: {product_name} ({file_size_mb:.1f} MB)")
                    downloaded_files.append(str(file_path))
                    skipped_files += 1
                    continue
                
                logger.info(f"Downloading {i}/{len(products)}: {product_name}")
                
                # Construct download URL
                download_url = f"{self.DOWNLOAD_URL}({product_id})/$value"
                
                # Download with streaming
                try:
                    response = self.session.get(
                        download_url,
                        timeout=300,  # 5 minutes per file
                        stream=True
                    )
                    
                    if response.status_code == 200:
                        
                        # Download with progress
                        total_size = int(response.headers.get('content-length', 0))
                        
                        with open(file_path, 'wb') as f:
                            if total_size == 0:
                                f.write(response.content)
                            else:
                                downloaded = 0
                                chunk_size = 8192
                                for chunk in response.iter_content(chunk_size=chunk_size):
                                    if chunk:
                                        f.write(chunk)
                                        downloaded += len(chunk)
                                        # Log progress every 10MB
                                        if downloaded % (10 * 1024 * 1024) < chunk_size:
                                            progress = (downloaded / total_size) * 100
                                            logger.info(f"  Progress: {progress:.1f}%")
                        
                        downloaded_files.append(str(file_path))
                        new_downloads += 1
                        logger.info(f"  Downloaded: {file_path.name}")
                        
                    elif response.status_code == 202:
                        # Product is being retrieved from long-term archive
                        logger.warning(f"  Product {product_name} is in long-term archive")
                        logger.warning(f"  This may take several hours. Skipping for now.")
                        logger.info(f"  You can retry later or request it manually at:")
                        logger.info(f"  https://dataspace.copernicus.eu/")
                    else:
                        logger.error(f"  Download failed: HTTP {response.status_code}")
                        logger.error(f"  {response.text[:500]}")
                        
                except requests.exceptions.Timeout:
                    logger.error(f"  Download timeout for {product_name}")
                except Exception as e:
                    logger.error(f"  Download error: {e}")
                
                # Small delay between downloads
                if i < len(products):
                    time.sleep(2)
            
            # Summary
            logger.info(f"Download complete:")
            logger.info(f"  - Total files available: {len(downloaded_files)}")
            logger.info(f"  - New downloads: {new_downloads}")
            logger.info(f"  - Already existed (skipped): {skipped_files}")
            
        except Exception as e:
            logger.error(f"Error during download: {e}")
            raise
        
        return downloaded_files
    
    def _save_metadata(self, products):
        """Save product metadata for reference"""
        metadata_file = self.output_dir / 'products_metadata.json'
        
        metadata = []
        for product in products:
            metadata.append({
                'id': product.get('Id'),
                'name': product.get('Name'),
                'size': product.get('ContentLength'),
                'content_date_start': product.get('ContentDate', {}).get('Start'),
                'content_date_end': product.get('ContentDate', {}).get('End'),
                'footprint': product.get('GeoFootprint', {}).get('coordinates') if product.get('GeoFootprint') else None,
                'product_type': next((attr.get('Value') for attr in product.get('Attributes', []) if attr.get('Name') == 'productType'), None),
                'download_url': f"{self.DOWNLOAD_URL}({product.get('Id')})/$value"
            })
        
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
        logger.info("Starting Methane Data Download (TROPOMI)")
        logger.info("=" * 60)
        
        # Connect to API
        self._connect()
        
        # Query products
        products = self._query_products()
        
        if len(products) == 0:
            logger.warning("No products found - check region and time period")
            # Create a dummy file to allow pipeline to continue
            dummy_file = self.output_dir / 'no_data_found.txt'
            dummy_file.write_text(
                f"No Sentinel-5P data found for:\n"
                f"Region: {self.region['name']}\n"
                f"Period: {self.timeframe['start_date']} to {self.timeframe['end_date']}\n"
                f"\nTry:\n"
                f"1. Expanding the bounding box\n"
                f"2. Using a different time period\n"
                f"3. Checking Copernicus data availability"
            )
            return [str(dummy_file)]
        
        # Save metadata
        self._save_metadata(products)
        
        # Download products
        downloaded_files = self._download_products(products)
        
        logger.info("=" * 60)
        logger.info(f"Methane data download complete: {len(downloaded_files)} files")
        logger.info("=" * 60)
        
        return downloaded_files


# Alternative: Google Earth Engine approach (if sentinelsat doesn't work)
class MethaneDownloaderGEE:
    """
    Alternative downloader using Google Earth Engine
    Requires: pip install earthengine-api
    """
    
    def __init__(self, config):
        self.config = config
        logger.warning(
            "Using Google Earth Engine downloader. "
            "You need to authenticate with: earthengine authenticate"
        )
    
    def download(self):
        """Download using GEE"""
        try:
            import ee
            
            # Initialize Earth Engine
            ee.Initialize()
            
            # Load Sentinel-5P CH4 dataset
            dataset = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_CH4')
            
            # Filter by region and date
            bbox = self.config['region']['bbox']
            region = ee.Geometry.Rectangle(bbox)
            
            filtered = dataset.filterBounds(region).filterDate(
                self.config['timeframe']['start_date'],
                self.config['timeframe']['end_date']
            )
            
            # Export or process
            logger.info("GEE dataset loaded - implement export logic as needed")
            
            return []
            
        except ImportError:
            logger.error("Google Earth Engine not installed. Run: pip install earthengine-api")
            raise


if __name__ == "__main__":
    # Test the downloader
    import yaml
    
    logging.basicConfig(level=logging.INFO)
    
    with open('../../config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    downloader = MethaneDownloader(config)
    files = downloader.download()
    
    print(f"\nDownloaded {len(files)} files:")
    for f in files:
        print(f"  - {f}")
