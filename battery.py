import math

class Battery:
    def __init__(self, capacity_wh, efficiency=0.9, initial_soc_percent=90, 
                 temp_c=25, cycle_lifetime=3000, calendar_lifetime_years=10):
        # Basic parameters
        self.nominal_capacity = capacity_wh  # Original capacity in Wh
        self.capacity = capacity_wh  # Current usable capacity (degrades over time)
        self.efficiency = efficiency
        self.soc = (initial_soc_percent / 100) * capacity_wh
        
        # Cycle tracking
        self.cycles = 0  # Equivalent full cycles
        self.charge_throughput_wh = 0  # Total energy charged
        self.discharge_throughput_wh = 0  # Total energy discharged
        
        # Degradation parameters
        self.cycle_lifetime = cycle_lifetime  # Cycles to 80% capacity
        self.calendar_lifetime_years = calendar_lifetime_years
        self.hours_elapsed = 0
        self.state_of_health = 1.0  # 1.0 = 100%, 0.8 = 80%
        
        # Temperature
        self.temp_c = temp_c
        self.temp_history = []  # For tracking thermal stress
        
        # Performance tracking
        self.last_degradation_check = 0  # Hour of last degradation update
        self.degradation_check_interval = 24  # Check degradation daily
        
    def update_temperature(self, temp_c):
        """Update battery temperature."""
        self.temp_c = temp_c
        self.temp_history.append(temp_c)
        
    def get_temperature_efficiency_factor(self):
        """Efficiency reduction based on temperature."""
        # Optimal range: 15-35°C
        if 15 <= self.temp_c <= 35:
            return 1.0
        elif self.temp_c < 15:
            # Cold reduces efficiency (linear drop below 15°C)
            return max(0.5, 1.0 - (15 - self.temp_c) * 0.02)
        else:
            # Heat reduces efficiency (linear drop above 35°C)
            return max(0.7, 1.0 - (self.temp_c - 35) * 0.01)
    
    def get_temperature_degradation_multiplier(self):
        """Accelerated degradation at high temps (Arrhenius-like)."""
        # Reference: 25°C is baseline (1.0x)
        # Every 10°C above doubles degradation rate
        temp_diff = self.temp_c - 25
        return 2 ** (temp_diff / 10)
    
    def calculate_cyclic_degradation(self):
        """Capacity fade from charge/discharge cycles."""
        # Simple linear model: degrade to 80% at rated cycle life
        cycle_fade = (self.cycles / self.cycle_lifetime) * 0.2
        return max(0, 1.0 - cycle_fade)
    
    def calculate_calendar_degradation(self):
        """Capacity fade from aging (time-based)."""
        years = self.hours_elapsed / 8760  # 8760 hours per year
        
        # Calendar aging (with temperature acceleration)
        avg_temp = sum(self.temp_history) / len(self.temp_history) if self.temp_history else self.temp_c
        temp_multiplier = 2 ** ((avg_temp - 25) / 10)
        
        # Square root model (typical for Li-ion calendar aging)
        calendar_fade = 0.2 * math.sqrt(years * temp_multiplier / self.calendar_lifetime_years)
        return max(0, 1.0 - calendar_fade)
    
    def update_state_of_health(self):
        """Combine cyclic and calendar degradation."""
        cyclic_soh = self.calculate_cyclic_degradation()
        calendar_soh = self.calculate_calendar_degradation()
        
        # Take the worse of the two (they compound independently)
        self.state_of_health = min(cyclic_soh, calendar_soh)
        
        # Update actual capacity
        self.capacity = self.nominal_capacity * self.state_of_health
        
        # Ensure SOC doesn't exceed new capacity
        if self.soc > self.capacity:
            self.soc = self.capacity
    # TODO Implement max charge current
    def charge(self, energy_wh):
        """Charge battery with temperature-adjusted efficiency."""
        temp_factor = self.get_temperature_efficiency_factor()
        effective_efficiency = self.efficiency * temp_factor
        
        charge_energy = energy_wh * effective_efficiency
        available_space = self.capacity - self.soc
        
        if charge_energy <= available_space:
            self.soc += charge_energy
            self.charge_throughput_wh += charge_energy
            excess = 0
        else:
            actual_charge = available_space
            self.soc = self.capacity
            self.charge_throughput_wh += actual_charge
            excess = (charge_energy - available_space) / effective_efficiency
        
        return excess
    
    def discharge(self, energy_wh):
        """Discharge battery with temperature-adjusted efficiency."""
        temp_factor = self.get_temperature_efficiency_factor()
        effective_efficiency = self.efficiency * temp_factor
        
        discharge_energy = energy_wh / effective_efficiency
        
        if self.soc >= discharge_energy:
            self.soc -= discharge_energy
            self.discharge_throughput_wh += discharge_energy
            
            # Update cycle count
            self.cycles += discharge_energy / self.nominal_capacity
            
            unmet = 0
        else:
            actual_discharge = self.soc
            self.discharge_throughput_wh += actual_discharge
            
            # Partial cycle
            self.cycles += actual_discharge / self.nominal_capacity
            
            unmet = (discharge_energy - self.soc) * effective_efficiency
            self.soc = 0
        
        return unmet
    
    def advance_hour(self, temp_c=None):
        """
        Call this once per simulation hour.
        Optionally update temperature for this hour.
        """
        self.hours_elapsed += 1
        
        if temp_c is not None:
            self.update_temperature(temp_c)
        
        # Update degradation periodically (not every hour for performance)
        if self.hours_elapsed - self.last_degradation_check >= self.degradation_check_interval:
            self.update_state_of_health()
            self.last_degradation_check = self.hours_elapsed
    
    def get_status(self):
        """Return comprehensive battery status."""
        return {
            'soc_wh': self.soc,
            'soc_percent': (self.soc / self.capacity) * 100,
            'capacity_wh': self.capacity,
            'capacity_percent': self.state_of_health * 100,
            'cycles': self.cycles,
            'state_of_health': self.state_of_health,
            'temperature_c': self.temp_c,
            'temp_efficiency_factor': self.get_temperature_efficiency_factor(),
            'hours_elapsed': self.hours_elapsed,
            'days_elapsed': self.hours_elapsed / 24,
            'years_elapsed': self.hours_elapsed / 8760,
            'end_of_life': self.state_of_health <= 0.8  # 80% = typical EOL
        }
    
    def print_status(self):
        """Print human-readable status."""
        status = self.get_status()
        print(f"Battery Status:")
        print(f"  SOC: {status['soc_percent']:.1f}% ({status['soc_wh']:.0f} Wh)")
        print(f"  Capacity: {status['capacity_wh']:.0f} Wh ({status['capacity_percent']:.1f}% of nominal)")
        print(f"  State of Health: {status['state_of_health']*100:.1f}%")
        print(f"  Cycles: {status['cycles']:.1f}")
        print(f"  Age: {status['years_elapsed']:.2f} years ({status['days_elapsed']:.1f} days, {status['hours_elapsed']} hours)")
        print(f"  Temperature: {status['temperature_c']:.1f}°C (efficiency: {status['temp_efficiency_factor']*100:.0f}%)")
        print(f"  End of Life: {'YES ⚠️' if status['end_of_life'] else 'No'}")