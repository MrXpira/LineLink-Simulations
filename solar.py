import os
import pandas as pd
import matplotlib.pyplot as plt
import glob
from datetime import datetime

import pvlib
from pvlib import iotools, location
from pvlib.irradiance import get_total_irradiance
from pvlib.pvarray import pvefficiency_adr

# Solar modeling for self-sufficiency
class Solar:
    def __init__(self, tilt, years=None, start_date=None, end_date=None, 
                 latitude=37.6875, longitude=-97.3356, timezone='US/Central', elevation=403,
                 p_stc=20.0, g_stc=1000.0):
        """
        Initialize Solar class with SAM data
        
        Parameters:
        - tilt: Panel tilt angle in degrees
        - efficiency: System efficiency (0-1)
        - years: List of years to include, or tuple (start_year, end_year), or None for all
        - start_date: Start date filter (datetime or string)
        - end_date: End date filter (datetime or string)  
        - latitude/longitude/timezone/elevation: Location parameters
        - p_stc: STC power rating in W
        - g_stc: STC irradiance in W/m2
        """
        self.tilt = tilt
        self.p_stc = p_stc
        self.g_stc = g_stc
        
        # Load and process SAM data
        self._load_sam_data(years, start_date, end_date)
        
        # Set up location
        self.loc = location.Location(latitude, longitude, timezone, elevation)
        
        # Calculate solar position and irradiance
        self._calculate_irradiance()
        
        # Calculate PV performance
        self._calculate_pv_performance()
    
    def _load_sam_data(self, years, start_date, end_date):
        """Load and filter SAM data based on year and date parameters"""
        SAM_DATA_DIR = os.path.join(os.path.dirname(__file__), 'data', 'sam-data')
        sam_files = glob.glob(os.path.join(SAM_DATA_DIR, '*.csv'))
        
        # Filter files by years if specified
        if years is not None:
            if isinstance(years, (tuple, list)) and len(years) == 2:
                start_year, end_year = years
                sam_files = [f for f in sam_files if start_year <= self._extract_year_from_filename(f) <= end_year]
            elif isinstance(years, list):
                years_set = set(years)
                sam_files = [f for f in sam_files if self._extract_year_from_filename(f) in years_set]
        
        # Read and concatenate selected files
        dfs = []
        for file in sam_files:
            df_temp = pd.read_csv(file, skiprows=2)  # Skip header rows
            dfs.append(df_temp)
        
        if not dfs:
            raise ValueError("No SAM data files found for the specified year range")
            
        # Combine all dataframes
        sam_data = pd.concat(dfs, ignore_index=True)
        
        # Create datetime index
        sam_data['datetime'] = pd.to_datetime(sam_data[['Year', 'Month', 'Day', 'Hour', 'Minute']])
        sam_data.set_index('datetime', inplace=True)
        
        # Sort by datetime
        sam_data = sam_data.sort_index()
        
        # Apply date filters
        if start_date is not None:
            if isinstance(start_date, str):
                start_date = pd.to_datetime(start_date)
            sam_data = sam_data[sam_data.index >= start_date]
            
        if end_date is not None:
            if isinstance(end_date, str):
                end_date = pd.to_datetime(end_date)
            sam_data = sam_data[sam_data.index <= end_date]
        
        # Map SAM data columns to expected format
        self.raw_data = pd.DataFrame({
            'ghi': sam_data['GHI'],
            'dhi': sam_data['DHI'], 
            'dni': sam_data['DNI'],
            'temp_air': sam_data['Temperature'],
            'wind_speed': sam_data['Wind Speed']
        })
    
    def _extract_year_from_filename(self, filename):
        """Extract year from SAM filename"""
        basename = os.path.basename(filename)
        # Filename format: wichita_ks_37.6875_-97.3356_nsrdb-GOES-aggregated-v4-0-0_60_YYYY.csv
        year_str = basename.split('_')[-1].split('.')[0]  # Extract YYYY from end
        return int(year_str)
    
    def _calculate_irradiance(self):
        """Calculate plane-of-array irradiance"""
        solpos = self.loc.get_solarposition(self.raw_data.index)
        
        ORIENT = 180  # South-facing
        
        total_irrad = get_total_irradiance(self.tilt, ORIENT,
                                           solpos.apparent_zenith, solpos.azimuth,
                                           self.raw_data.dni, self.raw_data.ghi, self.raw_data.dhi)
        
        self.raw_data['poa_global'] = total_irrad.poa_global
        self.raw_data['temp_pv'] = pvlib.temperature.faiman(self.raw_data.poa_global, 
                                                           self.raw_data.temp_air,
                                                           self.raw_data.wind_speed)
    
    def _calculate_pv_performance(self):
        """Calculate PV array performance using ADR model"""
        # ADR model parameters
        adr_params = {'k_a': 0.99924,
                      'k_d': -5.49097,
                      'tc_d': 0.01918,
                      'k_rs': 0.06999,
                      'k_rsh': 0.26144
                      }
        
        self.raw_data['eta_rel'] = pvefficiency_adr(self.raw_data['poa_global'], 
                                                   self.raw_data['temp_pv'], **adr_params)
        
        # Calculate power output
        self.raw_data['p_mp'] = (self.p_stc * self.raw_data['eta_rel'] * 
                                (self.raw_data['poa_global'] / self.g_stc))
    
    def tilt_optimization(self):
        """Calculate optimum tilt angle (placeholder)"""
        return self.loc.latitude  # Return latitude as default optimum
    
    def output(self, timestamp):
        """
        Get power output at a specific timestamp
        
        Parameters:
        - timestamp: datetime or string
        
        Returns:
        - Power output in W
        """
        if isinstance(timestamp, str):
            timestamp = pd.to_datetime(timestamp)
        
        # Find closest timestamp in data
        closest_idx = self.raw_data.index.get_indexer([timestamp], method='nearest')[0]
        return self.raw_data.iloc[closest_idx]['p_mp']
    
    def get_daily_profile(self, date):
        """
        Get power profile for a specific date
        
        Parameters:
        - date: date string (YYYY-MM-DD)
        
        Returns:
        - Series with power output for the day
        """
        return self.raw_data['p_mp'][date]
    
    def get_data_summary(self):
        """Return summary of loaded data"""
        return {
            'data_points': len(self.raw_data),
            'date_range': (self.raw_data.index.min(), self.raw_data.index.max()),
            'years_covered': sorted(self.raw_data.index.year.unique()),
            'location': f"{self.loc.latitude}°N, {self.loc.longitude}°W",
            'tilt': self.tilt,
            'p_stc': self.p_stc
        }
    
    def plot_performance_analysis(self, save_path='figures/'):
        """Generate performance analysis plots"""
        os.makedirs(save_path, exist_ok=True)
        
        # Efficiency vs Irradiance
        plt.figure(figsize=(10, 6))
        pc = plt.scatter(self.raw_data['poa_global'], self.raw_data['eta_rel'], 
                        c=self.raw_data['temp_pv'], cmap='jet', alpha=0.25)
        plt.colorbar(label='PV Temperature [C]', ax=plt.gca())
        plt.grid(alpha=0.5)
        plt.ylim(0.48)
        plt.xlabel('Plane-of-Array Irradiance [W/m²]')
        plt.ylabel('Relative Efficiency [-]')
        plt.title('PV Efficiency vs Irradiance')
        plt.savefig(os.path.join(save_path, 'efficiency_vs_irradiance.png'), dpi=150, bbox_inches='tight')
        plt.close()
        
        # Power vs Irradiance
        plt.figure(figsize=(10, 6))
        pc = plt.scatter(self.raw_data['poa_global'], self.raw_data['p_mp'], 
                        c=self.raw_data['temp_pv'], cmap='jet', alpha=0.25)
        plt.colorbar(label='PV Temperature [C]', ax=plt.gca())
        plt.grid(alpha=0.5)
        plt.xlabel('Plane-of-Array Irradiance [W/m²]')
        plt.ylabel('Array Power [W]')
        plt.title('PV Power Output vs Irradiance')
        plt.savefig(os.path.join(save_path, 'power_vs_irradiance.png'), dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"Performance plots saved to {save_path}")
    
    def plot_daily_profile(self, date='1998-08-05', save_path='figures/'):
        """Plot power profile for a specific day"""
        os.makedirs(save_path, exist_ok=True)
        
        try:
            daily_data = self.get_daily_profile(date)
            
            plt.figure(figsize=(12, 6))
            plt.plot(daily_data.index, daily_data.values)
            plt.xticks(rotation=45)
            plt.xlabel('Time')
            plt.ylabel('Power [W]')
            plt.title(f'PV Power Profile - {date}')
            plt.grid(alpha=0.5)
            plt.tight_layout()
            plt.savefig(os.path.join(save_path, 'daily_power_profile.png'), dpi=150, bbox_inches='tight')
            plt.close()
            
            print(f"Daily profile plot saved to {save_path}")
        except KeyError:
            print(f"No data available for date {date}")
    def print_status(self):
        """Print human-readable status."""
        summary = self.get_data_summary()
        print("Solar System Summary:")
        print(f"- Data points: {summary['data_points']}")
        print(f"- Date range: {summary['date_range'][0]} to {summary['date_range'][1]}")
        print(f"- Years covered: {summary['years_covered']}")
        print(f"- Location: {summary['location']}")
        print(f"- Tilt: {summary['tilt']}°")
        print(f"- STC Power: {summary['p_stc']} W")