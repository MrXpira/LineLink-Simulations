import pandas as pd
import matplotlib.pyplot as plt
from device import devices
from battery import Battery
from solar import Solar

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
# temp_df = pd.read_csv('data/temp.csv')  # Or 'solartemp.csv' for combined data

# hourly_loads = []
# for _, row in temp_df.iterrows():
#     temp = row['Module temperature']
#     load, active = calculate_load_at_temp(temp)
#     hourly_loads.append(load)
#     print(f"At {temp}°C: Total load = {load} W (active devices: {active})")


# # Save to CSV
# temp_df['Load'] = hourly_loads
# temp_df.to_csv('data/load_output.csv', index=False)
# print("Load data saved to data/load_output.csv")

# Solar Analysis Integration
print("\n=== SOLAR ANALYSIS ===")
# Create solar system using SAM data
solar_system = Solar(tilt=37.7)  # Uses all available years from SAM data

# Print solar system summary
summary = solar_system.get_data_summary()
print("Solar System Summary:")
print(f"- Data points: {summary['data_points']}")
print(f"- Date range: {summary['date_range'][0]} to {summary['date_range'][1]}")
print(f"- Years covered: {summary['years_covered']}")
print(f"- Location: {summary['location']}")
print(f"- Tilt: {summary['tilt']}°")
print(f"- STC Power: {summary['p_stc']} W")

# Generate solar analysis plots
solar_system.plot_performance_analysis()
solar_system.plot_daily_profile()

# Load calculations using temperature from SAM data
print("\n=== LOAD CALCULATIONS ===")
hourly_loads = []
active_devices_list = []

for i, (idx, row) in enumerate(solar_system.raw_data.iterrows()):
    temp = row['temp_air']
    load, active = calculate_load_at_temp(temp)
    hourly_loads.append(load)
    active_devices_list.append(active)
    # if i % 1000 == 0:  # Print every 1000th to reduce output
    #     print(f"At {idx}: {temp}°C -> Total load = {load} W (active devices: {active})")

# Create load DataFrame
load_df = pd.DataFrame({
    'datetime': solar_system.raw_data.index,
    'temperature': solar_system.raw_data['temp_air'],
    'load_watts': hourly_loads,
    'active_devices': active_devices_list
})

# Save to CSV
load_df.to_csv('data/load_output.csv', index=False)
print("Load data saved to data/load_output.csv")

print("\n=== BATTERY SIMULATION ===")

# Use solar data from the Solar class
# Now that load and solar data are aligned by timestamp, we can simulate directly

# Get solar power data
solar_power_data = solar_system.raw_data['p_mp']

# Initialize battery (example: 1000 Wh capacity, 90% efficiency, start at 50% SOC)
battery = Battery(capacity_wh=50, efficiency=0.9, initial_soc_percent=50)

# Simulate over the data period
soc_over_time = []
unmet_load_total = 0
solar_generation_total = 0
load_consumption_total = 0

for i, (solar_power, load_power) in enumerate(zip(solar_power_data, hourly_loads)):
    solar_generation_total += solar_power
    load_consumption_total += load_power
    
    net = solar_power - load_power
    if net > 0:
        # Excess solar power - charge battery
        excess = battery.charge(net)
    else:
        # Deficit - discharge battery
        unmet = battery.discharge(-net)
        unmet_load_total += unmet
    soc_over_time.append(battery.soc)

# Calculate self-sufficiency metrics
total_energy_needed = load_consumption_total
total_energy_generated = solar_generation_total
self_sufficiency_ratio = 1 - (unmet_load_total / total_energy_needed) if total_energy_needed > 0 else 1

print(f"Simulation Results:")
print(f"- Total solar generation: {total_energy_generated:.1f} Wh")
print(f"- Total load consumption: {total_energy_needed:.1f} Wh")
print(f"- Total unmet load: {unmet_load_total:.1f} Wh")
print(f"- Self-sufficiency ratio: {self_sufficiency_ratio:.1%}")

if unmet_load_total == 0:
    print("✓ System is fully self-sufficient in this simulation period!")
else:
    print(f"⚠ System requires additional capacity. Consider increasing battery size or solar capacity.")

# Plot SOC over time
plt.figure(figsize=(12, 6))
plt.plot(soc_over_time, label='Battery SOC (Wh)', linewidth=2)
plt.axhline(y=battery.capacity, color='red', linestyle='--', alpha=0.7, label='Battery Capacity')
plt.axhline(y=battery.capacity * 0.2, color='orange', linestyle='--', alpha=0.7, label='Min SOC (20%)')
plt.xlabel('Hour')
plt.ylabel('State of Charge (Wh)')
plt.title('Battery SOC Over Time')
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/battery_soc.png', dpi=150, bbox_inches='tight')
print("Battery SOC plot saved to figures/battery_soc.png")
plt.show()  # Commented out for terminal compatibility