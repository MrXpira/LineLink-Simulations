class Device:
    def __init__(self, name, min_temp, max_temp, power_watts, voltage_volts=None, description=""):
        self.name = name
        self.power_watts = power_watts
        self.voltage_volts = voltage_volts
        self.min_temp = min_temp
        self.max_temp = max_temp
        self.current_amps = power_watts / voltage_volts if voltage_volts else None
        self.description = description
    
    def describe_power(self):
        desc = f"Device: {self.name}\n  Power: {self.power_watts} W"
        if self.voltage_volts:
            desc += f"\n  Voltage: {self.voltage_volts} V\n  Current: {self.current_amps:.2f} A"
        if self.description:
            desc += f"\n  Description: {self.description}"
        return desc
    
    def energy_over_hours(self, hours):
        # Energy in watt-hours
        return self.power_watts * hours


# Instantiate devices
devices = [
    Device("microcontroller", -40, 85, 0.3, 5, "Low-power embedded controller"),
    # Device("heater", -40, -10, 21, 12, "Heating element for temperature control"),
    Device("screen", -25, 70, 0.3, 5, "Display screen"),
    #Device("fan", 30, 85, 5, 5, "Cooling fan")
]