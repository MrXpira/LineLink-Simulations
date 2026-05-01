import pandas as pd
import matplotlib.pyplot as plt
from device import Device
from battery import Battery
from solar import Solar
import math

def calculate_load_at_temp(current_temp, hour=None):
    """
    Calculate total power load (in watts) from devices that operate at the given temperature.
    Accounts for device schedule if hour is provided.
    
    Args:
        current_temp: Current temperature in Celsius
        hour: Hour of day (0-23) for schedule checking. If None, assumes all devices are on.
    """
    total_load = 0
    active_devices = []
    
    for device in devices:
        min_t = device.min_temp
        max_t = device.max_temp
        
        # Check if device operates at this temp
        if current_temp >= min_t and current_temp <= max_t:
            # Get power consumption based on schedule
            if hour is not None:
                power = device.get_power_at_hour(hour)
            else:
                power = device.power_watts
            total_load += power
            active_devices.append(device.name)
    
    return total_load, active_devices

if __name__ == "__main__":
    # Create solar system using SAM data
    solar_system = Solar(p_stc=50.0,tilt=37.7,years=[2019,2024])  # Uses all available years from SAM data
    # Initialize battery (example: 1000 Wh capacity, 90% efficiency, start at 50% SOC)
    battery = Battery(capacity_wh=48, efficiency=0.9, initial_soc_percent=50)
    # Instantiate devices
    devices = [
        Device("microcontroller", -40, 85, 0.3, 3.6, "Low-power embedded controller", schedule=[(6, 10)], powered_off_wattage=0.00005),
        #Device("heater", -40, 0, 21, 12, "Heating element for temperature control",schedule=[(0,23)]),
        Device("eink display", -25, 70, 1, 3.6, "Display screen", schedule=[(6, 23)], powered_off_wattage=0),
        #Device("alpha zeta screen", -25, 70, 0.0031, 5, "Display screen", schedule=[(6, 24)], powered_off_wattage=0),
        Device("led", -25, 85, .5, 3.6, "Display screen", schedule=[(8, 6)], powered_off_wattage=0),
        Device("cell", -25, 85, .5, 3.6, "Cell Module", schedule=[(8, 6)], powered_off_wattage=0),
        #Device("fan", 30, 85, 5, 5, "Cooling fan")
    ]

    hourly_loads = []
    active_devices_list = []

    #solar_power_data = solar_system.raw_data['p_mp']
    # Run the simulaiton for the given dates in the solar array system

    # Use solar data from the Solar class
    # Now that load and solar data are aligned by timestamp, we can simulate directly
    # Simulate over the data period
    soc_over_time = []
    unmet_load_total = 0
    solar_generation_total = 0
    load_consumption_total = 0
    total_hours = 0
    print("Running Simulation")
    for i, (idx, row) in enumerate(solar_system.raw_data.iterrows()):
        temp = row['temp_air'] # Extract the temp data
        solar_power = row['p_mp'] # Extract the solar data
        hour = idx.hour  # Extract hour from datetime index
        total_hours += 1
        if total_hours % 8760 == 0:
            print(f"Years Simulated: {total_hours/8760} of ")
        # Calculate the current hour load
        load, active = calculate_load_at_temp(temp, hour=hour)
        hourly_loads.append(load)
        active_devices_list.append(active)
        # if i % 1000 == 0:  # Print every 1000th to reduce output
        #     print(f"At {idx}: {temp}°C -> Total load = {load} W (active devices: {active})")
        # TODO DO NOT CHARGE THE BATTERY IF 100% charged (PASSTHROUGH)

        solar_generation_total += solar_power
        load_consumption_total += load
        net = solar_power - load

        if net >= 0:
            # Excess solar power -> charge battery
            excess = battery.charge(net)
        else:
            # Deficit - discharge battery
            unmet = battery.discharge(-net)
            unmet_load_total += unmet
        soc_over_time.append(battery.soc)
        battery.advance_hour(temp_c=temp)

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


    # Calculate self-sufficiency metrics
    total_energy_needed = load_consumption_total
    total_energy_generated = solar_generation_total
    self_sufficiency_ratio = 1 - (unmet_load_total / total_energy_needed) if total_energy_needed > 0 else 1

    # Describe each device once
    print("\n=== LOAD DESCRIPTION ===")
    for device in devices:
        print(device.describe_power())

    # Solar Analysis Integration
    print("\n=== SOLAR ANALYSIS ===")
    solar_system.print_status()

    print("\n=== BATTERY RESULTS ===")
    battery.print_status()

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
    plt.axhline(y=battery.nominal_capacity, color='green', linestyle='--', alpha=0.7, label='Nominal Battery Capacity')
    plt.axhline(y=battery.capacity, color='red', linestyle='--', alpha=0.7, label='Current Battery Capacity')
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

    # Generate solar analysis plots
    solar_system.plot_performance_analysis()
    solar_system.plot_daily_profile()