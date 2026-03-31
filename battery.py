# Battery modeling for self-sufficiency
class Battery:
    def __init__(self, capacity_wh, efficiency=0.9, initial_soc_percent=50):
        self.capacity = capacity_wh  # Total capacity in Wh
        self.efficiency = efficiency  # Charge/discharge efficiency
        self.soc = (initial_soc_percent / 100) * capacity_wh  # Current SOC in Wh
    
    def charge(self, energy_wh):
        """Charge battery with given energy (Wh), return excess if any."""
        charge_energy = energy_wh * self.efficiency
        available_space = self.capacity - self.soc
        if charge_energy <= available_space:
            self.soc += charge_energy
            return 0  # No excess
        else:
            self.soc = self.capacity
            return (charge_energy - available_space) / self.efficiency  # Excess solar energy
    
    def discharge(self, energy_wh):
        """Discharge battery for given energy (Wh), return unmet if any."""
        discharge_energy = energy_wh / self.efficiency
        if self.soc >= discharge_energy:
            self.soc -= discharge_energy
            return 0  # Met load
        else:
            unmet = (discharge_energy - self.soc) * self.efficiency
            self.soc = 0
            return unmet  # Unmet load energy

# TODO implement degredation 