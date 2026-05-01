class Device:
    def __init__(self, name, min_temp, max_temp, power_watts, voltage_volts=None, description="", schedule=None, powered_off_wattage=0):
        self.name = name
        self.power_watts = power_watts
        self.powered_off_wattage = powered_off_wattage
        self.voltage_volts = voltage_volts
        self.min_temp = min_temp
        self.max_temp = max_temp
        self.current_amps = power_watts / voltage_volts if voltage_volts else None
        self.description = description
        # schedule: list of tuples (start_hour, end_hour) for when device is on, e.g., [(8, 17), (19, 22)]
        self.schedule = schedule or []
    
    def describe_power(self):
        desc = f"Device: {self.name}\n  Power: {self.power_watts} W"
        if self.powered_off_wattage:
            desc += f"\n  Powered Off: {self.powered_off_wattage} W"
        if self.voltage_volts:
            desc += f"\n  Voltage: {self.voltage_volts} V\n  Current: {self.current_amps:.2f} A"
        if self.schedule:
            desc += f"\n  Schedule: {self.schedule}"
        if self.description:
            desc += f"\n  Description: {self.description}"
        return desc
    
    def is_powered_on(self, hour):
        """Check if device is powered on at the given hour (0-23)."""
        for start, end in self.schedule:
            if start <= hour < end:
                return True
        return False
    
    def get_power_at_hour(self, hour):
        """Get power consumption at given hour."""
        if self.is_powered_on(hour):
            return self.power_watts
        else:
            return self.powered_off_wattage
    
    def energy_over_hours(self, hours):
        # Energy in watt-hours, accounting for schedule
        if not self.schedule:
            # No schedule, always use full power
            return self.power_watts * hours
        
        total_energy = 0
        for hour in range(hours):
            hour_of_day = hour % 24
            total_energy += self.get_power_at_hour(hour_of_day)
        return total_energy