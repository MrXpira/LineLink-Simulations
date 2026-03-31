import pandas as pd
import matplotlib.pyplot as plt
from device import devices
from battery import Battery

def calculate_load_at_temp(current_temp):
    """
    Calculate total power load (in watts) from devices that operate at the given temperature.
    """
    total_load = 0
    active_devices = []
    
    for device in devices:
        min_t = device.min_temp
        max_t = device.max_temp
        
        # Check if device operates at this temp
        if current_temp >= min_t and current_temp <= max_t:
            total_load += device.power_watts
            active_devices.append(device.name)
    
    return total_load, active_devices

# Describe each
for device in devices:
    print(device.describe_power())
    print()

# Example: Load temp data and calculate hourly loads
temp_df = pd.read_csv('data/temp.csv')  # Or 'solartemp.csv' for combined data

hourly_loads = []
for _, row in temp_df.iterrows():
    temp = row['Module temperature']
    load, active = calculate_load_at_temp(temp)
    hourly_loads.append(load)
    print(f"At {temp}°C: Total load = {load} W (active devices: {active})")


# Save to CSV
temp_df['Load'] = hourly_loads
temp_df.to_csv('data/load_output.csv', index=False)
print("Load data saved to data/load_output.csv")


# Optional: Plot load vs. temp (integrate with power.py style)
# plt.plot(temp_df['Hours'], hourly_loads, label='Total Load (W)')
# plt.xlabel('Hour')
# plt.ylabel('Load (W)')
# plt.title('Temperature-Dependent Load Over Time')
# plt.legend()

solar_df = pd.read_csv('data/solartemp.csv')
load_df = pd.read_csv('data/load_output.csv')
net_power = solar_df['DC inverter input power'] - load_df['Load']

# Initialize battery (example: 1000 Wh capacity, 90% efficiency, start at 50% SOC)
battery = Battery(capacity_wh=100000, efficiency=0.9, initial_soc_percent=100)

# Simulate over the data period (extend for year by repeating if needed)
# For simplicity, simulate the available hours; for full year, you'd need annual data
soc_over_time = []
unmet_load_total = 0

for i, (solar, load) in enumerate(zip(solar_df['DC inverter input power'], load_df['Load'])):
    net = solar - load
    if net > 0:
        excess = battery.charge(net)
    else:
        unmet = battery.discharge(-net)
        unmet_load_total += unmet
    soc_over_time.append(battery.soc)

# Check self-sufficiency (if unmet_load_total == 0, fully self-sufficient in this period)
if unmet_load_total == 0:
    print("System is self-sufficient in this simulation period.")
else:
    print(f"Total unmet load: {unmet_load_total:.2f} Wh. Battery capacity may need increase.")

# Plot SOC over time
plt.figure()
plt.plot(soc_over_time, label='Battery SOC (Wh)')
plt.xlabel('Hour')
plt.ylabel('State of Charge (Wh)')
plt.title('Battery SOC Over Time')
plt.legend()
plt.savefig('figures/battery_soc.png')
print("Battery SOC plot saved to figures/battery_soc.png")
plt.show()  # Commented out for terminal compatibility