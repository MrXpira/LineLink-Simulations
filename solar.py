# Solar modeling for self-sufficiency
class Solar:
    def __init__(self, tilt, efficiency=0.9):
        self.tilt = tilt  # Total capacity in Wh
        self.efficiency = efficiency  # Charge/discharge efficiency
    
    # TODO implement optimization calculation of the tilt
    # Calculates the optimum tilt
    def tilt_optimization():
        return 0
    
    def output(self, irradiance):
        return 0 # Generated wHs
