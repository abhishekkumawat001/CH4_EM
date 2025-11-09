"""
Anomaly Detection Module

Uses Gaussian Mixture Model to detect abnormal methane emissions.
"""

import os
import logging
from pathlib import Path
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detect emission anomalies using Gaussian Mixture Models"""
    
    def __init__(self, config):
        """
        Initialize detector with configuration
        
        Args:
            config: Configuration dictionary from YAML
        """
        self.config = config
        self.results_dir = Path(config['paths']['results'])
        self.plots_dir = Path(config['paths']['plots'])
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.plots_dir.mkdir(parents=True, exist_ok=True)
        
        self.detection_config = config['anomaly_detection']
        self.gmm_config = self.detection_config['gmm']
    
    def _load_processed_data(self, data_file):
        """Load processed emissions data"""
        logger.info(f"Loading data from: {data_file}")
        
        df = pd.read_csv(data_file)
        df['time'] = pd.to_datetime(df['time'])
        
        logger.info(f"Loaded {len(df)} observations")
        
        return df
    
    def _prepare_features(self, df):
        """Prepare features for GMM"""
        logger.info("Preparing features for anomaly detection...")
        
        # Primary feature: CH4 concentration
        features = df[['CH4_concentration']].copy()
        
        # Optional: add wind speed as a feature
        # features['wind_speed'] = df['wind_speed']
        
        # Standardize features
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        return features_scaled, scaler
    
    def _fit_gmm(self, features):
        """Fit Gaussian Mixture Model"""
        logger.info("Fitting Gaussian Mixture Model...")
        logger.info(f"Number of components: {self.gmm_config['n_components']}")
        
        gmm = GaussianMixture(
            n_components=self.gmm_config['n_components'],
            covariance_type=self.gmm_config['covariance_type'],
            random_state=self.gmm_config['random_state'],
            max_iter=200
        )
        
        gmm.fit(features)
        
        logger.info("GMM fitted successfully")
        logger.info(f"Converged: {gmm.converged_}")
        logger.info(f"Number of iterations: {gmm.n_iter_}")
        
        return gmm
    
    def _classify_clusters(self, df, cluster_labels, gmm):
        """Classify clusters as Normal, Moderate, or High"""
        logger.info("Classifying emission clusters...")
        
        # Get mean CH4 concentration for each cluster
        cluster_means = []
        for i in range(self.gmm_config['n_components']):
            cluster_mask = cluster_labels == i
            mean_ch4 = df.loc[cluster_mask, 'CH4_concentration'].mean()
            cluster_means.append((i, mean_ch4))
        
        # Sort clusters by mean concentration
        cluster_means.sort(key=lambda x: x[1])
        
        # Map clusters to categories
        cluster_mapping = {}
        
        if self.gmm_config['n_components'] == 3:
            # 3 clusters: Normal, Moderate, High
            cluster_mapping[cluster_means[0][0]] = 'Normal'
            cluster_mapping[cluster_means[1][0]] = 'Moderate'
            cluster_mapping[cluster_means[2][0]] = 'High'
        elif self.gmm_config['n_components'] == 2:
            # 2 clusters: Normal, High
            cluster_mapping[cluster_means[0][0]] = 'Normal'
            cluster_mapping[cluster_means[1][0]] = 'High'
        else:
            # 4+ clusters: Normal, Low-Moderate, Moderate, High, etc.
            cluster_mapping[cluster_means[0][0]] = 'Normal'
            for i in range(1, len(cluster_means) - 1):
                cluster_mapping[cluster_means[i][0]] = f'Moderate-{i}'
            cluster_mapping[cluster_means[-1][0]] = 'High'
        
        # Apply mapping
        category_labels = [cluster_mapping[label] for label in cluster_labels]
        
        # Log cluster information
        for cluster_id, mean_ch4 in cluster_means:
            category = cluster_mapping[cluster_id]
            count = sum(cluster_labels == cluster_id)
            logger.info(f"Cluster {cluster_id} ({category}): mean={mean_ch4:.1f} ppb, count={count}")
        
        return category_labels, cluster_mapping
    
    def _generate_statistics(self, df):
        """Generate summary statistics"""
        logger.info("Generating statistics...")
        
        stats = {
            'total_observations': len(df),
            'normal_count': len(df[df['emission_category'] == 'Normal']),
            'moderate_count': len(df[df['emission_category'] == 'Moderate']),
            'high_count': len(df[df['emission_category'] == 'High']),
            'mean_concentration': float(df['CH4_concentration'].mean()),
            'std_concentration': float(df['CH4_concentration'].std()),
            'baseline': float(df[df['emission_category'] == 'Normal']['CH4_concentration'].mean()),
            'peak_concentration': float(df['CH4_concentration'].max()),
            'peak_date': str(df.loc[df['CH4_concentration'].idxmax(), 'time'])
        }
        
        # Calculate percentages
        stats['normal_pct'] = (stats['normal_count'] / stats['total_observations']) * 100
        stats['moderate_pct'] = (stats['moderate_count'] / stats['total_observations']) * 100
        stats['high_pct'] = (stats['high_count'] / stats['total_observations']) * 100
        
        return stats
    
    def _create_visualizations(self, df, stats):
        """Create visualization plots"""
        logger.info("Creating visualizations...")
        
        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (14, 10)
        
        # 1. Time series plot
        fig, axes = plt.subplots(3, 1, figsize=(14, 10))
        
        # CH4 concentration over time
        for category in ['Normal', 'Moderate', 'High']:
            mask = df['emission_category'] == category
            if mask.sum() > 0:
                axes[0].scatter(df.loc[mask, 'time'], df.loc[mask, 'CH4_concentration'], 
                              label=category, alpha=0.6, s=20)
        
        axes[0].set_xlabel('Date')
        axes[0].set_ylabel('CH₄ Concentration (ppb)')
        axes[0].set_title('Methane Concentration Time Series with Anomaly Classification')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)
        
        # Wind speed
        axes[1].plot(df['time'], df['wind_speed'], color='steelblue', linewidth=1)
        axes[1].set_xlabel('Date')
        axes[1].set_ylabel('Wind Speed (m/s)')
        axes[1].set_title('Wind Speed')
        axes[1].grid(True, alpha=0.3)
        
        # Temperature
        axes[2].plot(df['time'], df['temperature'], color='coral', linewidth=1)
        axes[2].set_xlabel('Date')
        axes[2].set_ylabel('Temperature (°C)')
        axes[2].set_title('Temperature')
        axes[2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'timeseries_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Distribution plot
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # CH4 distribution by category
        for category in ['Normal', 'Moderate', 'High']:
            mask = df['emission_category'] == category
            if mask.sum() > 0:
                axes[0, 0].hist(df.loc[mask, 'CH4_concentration'], bins=30, 
                              alpha=0.5, label=category)
        
        axes[0, 0].set_xlabel('CH₄ Concentration (ppb)')
        axes[0, 0].set_ylabel('Frequency')
        axes[0, 0].set_title('CH₄ Concentration Distribution by Category')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Box plot
        category_order = ['Normal', 'Moderate', 'High']
        valid_categories = [cat for cat in category_order if cat in df['emission_category'].values]
        
        if len(valid_categories) > 0:
            sns.boxplot(data=df[df['emission_category'].isin(valid_categories)], 
                       x='emission_category', y='CH4_concentration', 
                       order=valid_categories, ax=axes[0, 1])
            axes[0, 1].set_xlabel('Emission Category')
            axes[0, 1].set_ylabel('CH₄ Concentration (ppb)')
            axes[0, 1].set_title('CH₄ Distribution by Category')
            axes[0, 1].grid(True, alpha=0.3)
        
        # Pie chart
        counts = [stats['normal_count'], stats['moderate_count'], stats['high_count']]
        labels = [f"Normal\n({stats['normal_pct']:.1f}%)", 
                 f"Moderate\n({stats['moderate_pct']:.1f}%)", 
                 f"High\n({stats['high_pct']:.1f}%)"]
        colors = ['#2ecc71', '#f39c12', '#e74c3c']
        
        axes[1, 0].pie(counts, labels=labels, colors=colors, autopct='%d', startangle=90)
        axes[1, 0].set_title('Emission Category Distribution')
        
        # Wind rose (simplified)
        wind_dir_bins = np.linspace(-180, 180, 9)
        wind_hist, _ = np.histogram(df['wind_direction'], bins=wind_dir_bins)
        
        axes[1, 1].bar(range(len(wind_hist)), wind_hist, color='skyblue')
        axes[1, 1].set_xlabel('Wind Direction Bin')
        axes[1, 1].set_ylabel('Frequency')
        axes[1, 1].set_title('Wind Direction Distribution')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.plots_dir / 'statistical_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Saved visualizations to: {self.plots_dir}")
    
    def _save_results(self, df, stats, cluster_mapping):
        """Save detection results"""
        # Save full dataset with classifications
        output_file = self.results_dir / 'methane_emissions_classified.csv'
        df.to_csv(output_file, index=False)
        logger.info(f"Saved classified data to: {output_file}")
        
        # Save anomalies only
        anomalies = df[df['emission_category'].isin(['Moderate', 'High'])]
        anomaly_file = self.results_dir / 'anomaly_report.csv'
        anomalies.to_csv(anomaly_file, index=False)
        logger.info(f"Saved anomaly report to: {anomaly_file}")
        
        # Save statistics
        stats['cluster_mapping'] = cluster_mapping
        stats_file = self.results_dir / 'emission_summary.json'
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        logger.info(f"Saved summary statistics to: {stats_file}")
    
    def detect(self, data_file):
        """
        Main detection method
        
        Args:
            data_file: Path to processed data CSV
            
        Returns:
            Dictionary with detection results and statistics
        """
        logger.info("=" * 60)
        logger.info("Starting Anomaly Detection")
        logger.info("=" * 60)
        
        # Load data
        df = self._load_processed_data(data_file)
        
        # Prepare features
        features, scaler = self._prepare_features(df)
        
        # Fit GMM
        gmm = self._fit_gmm(features)
        
        # Predict clusters
        cluster_labels = gmm.predict(features)
        
        # Classify clusters
        category_labels, cluster_mapping = self._classify_clusters(df, cluster_labels, gmm)
        
        # Add results to dataframe
        df['cluster'] = cluster_labels
        df['emission_category'] = category_labels
        
        # Generate statistics
        stats = self._generate_statistics(df)
        
        # Create visualizations
        self._create_visualizations(df, stats)
        
        # Save results
        self._save_results(df, stats, cluster_mapping)
        
        logger.info("=" * 60)
        logger.info("Anomaly detection complete")
        logger.info("=" * 60)
        
        return stats


if __name__ == "__main__":
    # Test the detector
    import yaml
    
    logging.basicConfig(level=logging.INFO)
    
    with open('../../config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    detector = AnomalyDetector(config)
    
    # Use sample data for testing
    data_file = Path(config['paths']['processed_data']) / 'methane_emissions.csv'
    
    if data_file.exists():
        results = detector.detect(str(data_file))
        print("\nDetection Results:")
        print(json.dumps(results, indent=2))
    else:
        print(f"Data file not found: {data_file}")
        print("Run preprocessing first")
