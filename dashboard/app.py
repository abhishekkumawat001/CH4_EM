"""
Methane Emissions Monitoring Dashboard

Interactive Streamlit dashboard for visualizing methane emissions and anomalies.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
from datetime import datetime
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

# Page configuration
st.set_page_config(
    page_title="Methane Emissions Monitor",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #2c3e50;
        text-align: center;
        padding: 1rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3498db;
    }
    .alert-high {
        background-color: #fee;
        border-left: 4px solid #e74c3c;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .alert-moderate {
        background-color: #fef5e7;
        border-left: 4px solid #f39c12;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    """Load processed emissions data"""
    try:
        # Try to load classified data first
        data_path = Path('data/results/methane_emissions_classified.csv')
        if not data_path.exists():
            # Fall back to processed data
            data_path = Path('data/processed/methane_emissions.csv')
        
        if not data_path.exists():
            return None, "Data file not found. Please run the pipeline first."
        
        df = pd.read_csv(data_path)
        df['time'] = pd.to_datetime(df['time'])
        
        return df, None
    except Exception as e:
        return None, f"Error loading data: {str(e)}"


@st.cache_data
def load_summary():
    """Load summary statistics"""
    try:
        summary_path = Path('data/results/emission_summary.json')
        if summary_path.exists():
            with open(summary_path, 'r') as f:
                return json.load(f)
        return None
    except Exception as e:
        st.warning(f"Could not load summary: {e}")
        return None


def render_header():
    """Render dashboard header"""
    st.markdown('<div class="main-header">🛰️ Methane Emissions Monitoring Dashboard</div>', 
                unsafe_allow_html=True)
    st.markdown("---")


def render_sidebar(df):
    """Render sidebar with filters"""
    st.sidebar.header("📊 Filters & Controls")
    
    # Date range filter
    st.sidebar.subheader("Date Range")
    min_date = df['time'].min().date()
    max_date = df['time'].max().date()
    
    date_range = st.sidebar.date_input(
        "Select date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    # Category filter
    st.sidebar.subheader("Emission Category")
    if 'emission_category' in df.columns:
        categories = st.sidebar.multiselect(
            "Select categories",
            options=['Normal', 'Moderate', 'High'],
            default=['Normal', 'Moderate', 'High']
        )
    else:
        categories = None
    
    # CH4 concentration range
    st.sidebar.subheader("CH₄ Concentration Range")
    ch4_min = float(df['CH4_concentration'].min())
    ch4_max = float(df['CH4_concentration'].max())
    
    ch4_range = st.sidebar.slider(
        "Filter by CH₄ (ppb)",
        min_value=ch4_min,
        max_value=ch4_max,
        value=(ch4_min, ch4_max)
    )
    
    # Apply filters
    filtered_df = df.copy()
    
    if len(date_range) == 2:
        filtered_df = filtered_df[
            (filtered_df['time'].dt.date >= date_range[0]) &
            (filtered_df['time'].dt.date <= date_range[1])
        ]
    
    if categories and 'emission_category' in df.columns:
        filtered_df = filtered_df[filtered_df['emission_category'].isin(categories)]
    
    filtered_df = filtered_df[
        (filtered_df['CH4_concentration'] >= ch4_range[0]) &
        (filtered_df['CH4_concentration'] <= ch4_range[1])
    ]
    
    st.sidebar.markdown("---")
    st.sidebar.info(f"📍 Showing {len(filtered_df):,} of {len(df):,} observations")
    
    return filtered_df


def render_metrics(df, summary):
    """Render key metrics"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Observations",
            value=f"{len(df):,}",
            delta=None
        )
    
    with col2:
        mean_ch4 = df['CH4_concentration'].mean()
        st.metric(
            label="Mean CH₄ (ppb)",
            value=f"{mean_ch4:.0f}",
            delta=f"{mean_ch4 - (summary.get('baseline', mean_ch4)):.0f}" if summary else None
        )
    
    with col3:
        if 'emission_category' in df.columns:
            high_count = len(df[df['emission_category'] == 'High'])
            high_pct = (high_count / len(df)) * 100
            st.metric(
                label="High Anomalies",
                value=f"{high_count:,}",
                delta=f"{high_pct:.1f}%"
            )
        else:
            st.metric(label="High Anomalies", value="N/A")
    
    with col4:
        max_ch4 = df['CH4_concentration'].max()
        st.metric(
            label="Peak CH₄ (ppb)",
            value=f"{max_ch4:.0f}",
            delta=None
        )


def render_timeseries_plot(df):
    """Render time series plot"""
    st.subheader("📈 Methane Concentration Time Series")
    
    if 'emission_category' in df.columns:
        color_map = {
            'Normal': '#2ecc71',
            'Moderate': '#f39c12',
            'High': '#e74c3c'
        }
        
        fig = px.scatter(
            df,
            x='time',
            y='CH4_concentration',
            color='emission_category',
            color_discrete_map=color_map,
            title='CH₄ Concentration Over Time',
            labels={
                'time': 'Date',
                'CH4_concentration': 'CH₄ Concentration (ppb)',
                'emission_category': 'Category'
            },
            hover_data=['wind_speed', 'temperature']
        )
    else:
        fig = px.line(
            df,
            x='time',
            y='CH4_concentration',
            title='CH₄ Concentration Over Time',
            labels={
                'time': 'Date',
                'CH4_concentration': 'CH₄ Concentration (ppb)'
            }
        )
    
    fig.update_layout(
        height=500,
        hovermode='closest',
        template='plotly_white'
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_distribution_plot(df):
    """Render distribution plots"""
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 CH₄ Distribution")
        
        if 'emission_category' in df.columns:
            fig = px.histogram(
                df,
                x='CH4_concentration',
                color='emission_category',
                nbins=50,
                title='CH₄ Concentration Distribution',
                color_discrete_map={
                    'Normal': '#2ecc71',
                    'Moderate': '#f39c12',
                    'High': '#e74c3c'
                }
            )
        else:
            fig = px.histogram(
                df,
                x='CH4_concentration',
                nbins=50,
                title='CH₄ Concentration Distribution'
            )
        
        fig.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📦 Category Breakdown")
        
        if 'emission_category' in df.columns:
            category_counts = df['emission_category'].value_counts()
            
            fig = px.pie(
                values=category_counts.values,
                names=category_counts.index,
                title='Emission Category Distribution',
                color=category_counts.index,
                color_discrete_map={
                    'Normal': '#2ecc71',
                    'Moderate': '#f39c12',
                    'High': '#e74c3c'
                }
            )
            
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Run anomaly detection to see category breakdown")


def render_weather_correlation(df):
    """Render weather correlation plots"""
    st.subheader("🌤️ Weather Correlations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.scatter(
            df,
            x='wind_speed',
            y='CH4_concentration',
            color='emission_category' if 'emission_category' in df.columns else None,
            title='CH₄ vs Wind Speed',
            labels={
                'wind_speed': 'Wind Speed (m/s)',
                'CH4_concentration': 'CH₄ Concentration (ppb)'
            },
            trendline='ols' if len(df) > 10 else None
        )
        fig.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.scatter(
            df,
            x='temperature',
            y='CH4_concentration',
            color='emission_category' if 'emission_category' in df.columns else None,
            title='CH₄ vs Temperature',
            labels={
                'temperature': 'Temperature (°C)',
                'CH4_concentration': 'CH₄ Concentration (ppb)'
            },
            trendline='ols' if len(df) > 10 else None
        )
        fig.update_layout(height=400, template='plotly_white')
        st.plotly_chart(fig, use_container_width=True)


def render_anomaly_table(df):
    """Render anomaly events table"""
    if 'emission_category' not in df.columns:
        return
    
    st.subheader("⚠️ High Emission Events")
    
    high_emissions = df[df['emission_category'] == 'High'].copy()
    
    if len(high_emissions) > 0:
        high_emissions = high_emissions.sort_values('CH4_concentration', ascending=False)
        
        # Format for display
        display_df = high_emissions[['time', 'CH4_concentration', 'wind_speed', 'temperature']].copy()
        display_df.columns = ['Date/Time', 'CH₄ (ppb)', 'Wind Speed (m/s)', 'Temp (°C)']
        display_df['Date/Time'] = display_df['Date/Time'].dt.strftime('%Y-%m-%d %H:%M')
        
        st.dataframe(
            display_df.head(20),
            use_container_width=True,
            hide_index=True
        )
        
        # Download button
        csv = high_emissions.to_csv(index=False)
        st.download_button(
            label="📥 Download All High Emission Events",
            data=csv,
            file_name=f"high_emissions_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    else:
        st.success("✅ No high emission events detected in the selected period")


def render_summary_stats(df):
    """Render detailed statistics"""
    with st.expander("📋 Detailed Statistics", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.write("**CH₄ Statistics**")
            st.write(f"Mean: {df['CH4_concentration'].mean():.2f} ppb")
            st.write(f"Median: {df['CH4_concentration'].median():.2f} ppb")
            st.write(f"Std Dev: {df['CH4_concentration'].std():.2f} ppb")
            st.write(f"Min: {df['CH4_concentration'].min():.2f} ppb")
            st.write(f"Max: {df['CH4_concentration'].max():.2f} ppb")
        
        with col2:
            st.write("**Weather Statistics**")
            st.write(f"Mean Wind Speed: {df['wind_speed'].mean():.2f} m/s")
            st.write(f"Mean Temperature: {df['temperature'].mean():.2f} °C")
            if 'wind_direction' in df.columns:
                st.write(f"Mean Wind Dir: {df['wind_direction'].mean():.1f}°")
        
        with col3:
            st.write("**Time Range**")
            st.write(f"Start: {df['time'].min().strftime('%Y-%m-%d')}")
            st.write(f"End: {df['time'].max().strftime('%Y-%m-%d')}")
            st.write(f"Duration: {(df['time'].max() - df['time'].min()).days} days")
            st.write(f"Observations: {len(df):,}")


def main():
    """Main dashboard function"""
    # Render header
    render_header()
    
    # Load data
    with st.spinner("Loading data..."):
        df, error = load_data()
    
    if error or df is None:
        st.error(f"❌ {error}")
        st.info(
            "Please run the pipeline first:\n"
            "```bash\n"
            "python run_pipeline.py\n"
            "```"
        )
        return
    
    # Load summary
    summary = load_summary()
    
    # Render sidebar and get filtered data
    filtered_df = render_sidebar(df)
    
    # Render main content
    render_metrics(filtered_df, summary)
    
    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Time Series",
        "📊 Distributions",
        "🌤️ Weather",
        "⚠️ Anomalies"
    ])
    
    with tab1:
        render_timeseries_plot(filtered_df)
        render_summary_stats(filtered_df)
    
    with tab2:
        render_distribution_plot(filtered_df)
    
    with tab3:
        render_weather_correlation(filtered_df)
    
    with tab4:
        render_anomaly_table(filtered_df)
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: gray;'>"
        "Methane Emissions Monitoring System | "
        "Data: TROPOMI Sentinel-5P & ERA5 | "
        f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        "</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
