import tkinter as tk
from tkinter import ttk
import math
import time
import random
import tkintermapview

# -----------------------------
# Aircraft Database
# -----------------------------
aircraft_db = {
    "Cessna172": {
        "fuel_capacity": 212,
        "cruise_speed": 226,
        "burn_rate": 36
    },
    "A320": {
        "fuel_capacity": 24210,
        "cruise_speed": 828,
        "burn_rate": 2500
    },
    "B737": {
        "fuel_capacity": 26000,
        "cruise_speed": 842,
        "burn_rate": 2600
    }
}

# -----------------------------
# Wind Model
# -----------------------------
def wind_effect():
    return random.uniform(-40, 40)

# -----------------------------
# Burn Rate
# -----------------------------
def burn_rate(base, throttle, altitude):
    altitude_eff = 1 - (altitude / 40000) * 0.12
    return base * (throttle/100) * altitude_eff

# -----------------------------
# Speed Model
# -----------------------------
def speed_model(base, throttle, wind):
    speed = base * (0.65 + 0.35*(throttle/100))
    return max(120, speed + wind)


class FlightUI:

    def __init__(self, root):

        self.root = root
        root.title("Real Time Flight Range Detector")
        root.geometry("1100x650")

        left = tk.Frame(root)
        left.pack(side="left", fill="y", padx=10)

        right = tk.Frame(root)
        right.pack(side="right", fill="both", expand=True)

        # Aircraft
        ttk.Label(left, text="Aircraft").pack()
        self.aircraft = ttk.Combobox(left)
        self.aircraft["values"] = list(aircraft_db.keys())
        self.aircraft.pack()

        # Fuel
        ttk.Label(left, text="Fuel (L)").pack()
        self.fuel_entry = ttk.Entry(left)
        self.fuel_entry.pack()

        # Cruise Altitude
        ttk.Label(left, text="Cruise Altitude (ft)").pack()
        self.cruise_alt = ttk.Entry(left)
        self.cruise_alt.pack()

        # Direction
        ttk.Label(left, text="Direction (deg)").pack()
        self.direction = ttk.Entry(left)
        self.direction.pack()

        # Simulation Speed
        ttk.Label(left, text="Simulation Speed (1-50)").pack()
        self.sim_speed = ttk.Entry(left)
        self.sim_speed.insert(0,"5")
        self.sim_speed.pack()

        # Source
        ttk.Label(left, text="Source Latitude").pack()
        self.src_lat = ttk.Entry(left)
        self.src_lat.insert(0,"12.9716")
        self.src_lat.pack()

        ttk.Label(left, text="Source Longitude").pack()
        self.src_lon = ttk.Entry(left)
        self.src_lon.insert(0,"77.5946")
        self.src_lon.pack()

        ttk.Button(left, text="Start Flight", command=self.start).pack(pady=10)

        # Output
        self.phase = ttk.Label(left, text="Phase:")
        self.phase.pack()

        self.altitude = ttk.Label(left, text="Altitude:")
        self.altitude.pack()

        self.throttle = ttk.Label(left, text="Throttle:")
        self.throttle.pack()

        self.wind = ttk.Label(left, text="Wind:")
        self.wind.pack()

        self.range = ttk.Label(left, text="Range:")
        self.range.pack()

        self.fuel = ttk.Label(left, text="Fuel:")
        self.fuel.pack()

        self.warning = ttk.Label(left, text="", foreground="red")
        self.warning.pack()

        # Map
        self.map = tkintermapview.TkinterMapView(right)
        self.map.pack(fill="both", expand=True)

        self.range_polygon = None
        self.running = False


    # -----------------------------
    # Draw Range Circle
    # -----------------------------
    def draw_range_circle(self, lat, lon, radius_km):

        points = []

        for i in range(36):
            angle = math.radians(i * 10)

            dlat = (radius_km / 111) * math.cos(angle)
            dlon = (radius_km / (111 * math.cos(math.radians(lat)))) * math.sin(angle)

            points.append((lat + dlat, lon + dlon))

        return self.map.set_polygon(points)


    # -----------------------------
    # Start
    # -----------------------------
    def start(self):

        self.running = True

        plane = self.aircraft.get()
        self.data = aircraft_db[plane]

        self.fuel_remaining = float(self.fuel_entry.get())
        self.cruise_altitude = float(self.cruise_alt.get())
        self.heading = math.radians(float(self.direction.get()))
        self.speed_multiplier = float(self.sim_speed.get())

        self.lat = float(self.src_lat.get())
        self.lon = float(self.src_lon.get())

        self.alt = 0
        self.phase_state = "TAKEOFF"

        self.map.set_position(self.lat, self.lon)
        self.map.set_zoom(6)

        self.update()


    # -----------------------------
    # Update Loop
    # -----------------------------
    def update(self):

        if not self.running:
            return

        fuel_ratio = self.fuel_remaining / self.data["fuel_capacity"]

        # -----------------------------
        # Flight Phases
        # -----------------------------
        if self.phase_state == "TAKEOFF":

            throttle = 95
            self.alt += 150 * self.speed_multiplier

            if self.alt >= self.cruise_altitude:
                self.alt = self.cruise_altitude
                self.phase_state = "CRUISE"


        elif self.phase_state == "CRUISE":

            throttle = 75 + math.sin(time.time()) * 5
            self.alt = self.cruise_altitude

            # Calculate performance
            burn = burn_rate(self.data["burn_rate"], throttle, self.alt)
            speed = speed_model(self.data["cruise_speed"], throttle, 0)

            endurance = self.fuel_remaining / burn
            range_km = speed * endurance

            # estimate descent distance (3 deg glide approx)
            descent_distance = self.alt * 0.003

            reserve_distance = 50  # km reserve

            # start descent when range almost finished
            if range_km <= descent_distance + reserve_distance:
                self.phase_state = "DESCENT"


        elif self.phase_state == "DESCENT":

            throttle = 55
            self.alt -= 120 * self.speed_multiplier

            if self.alt <= 2000:
                self.phase_state = "LANDING"


        elif self.phase_state == "LANDING":

            throttle = 40
            self.alt -= 80 * self.speed_multiplier

            # prevent negative altitude
            if self.alt <= 0:
                self.alt = 0
                self.phase_state = "LANDED"
        
        elif self.phase_state == "LANDED":
            throttle = 0
            self.running = False


        # Wind
        wind = wind_effect()

        # Performance
        burn = burn_rate(self.data["burn_rate"], throttle, self.alt)
        speed = speed_model(self.data["cruise_speed"], throttle, wind)

        endurance = self.fuel_remaining / burn
        range_km = speed * endurance

        # Movement
        distance = (speed / 3600) * self.speed_multiplier

        self.lat += (distance/111) * math.cos(self.heading)
        self.lon += (distance/(111*math.cos(math.radians(self.lat)))) * math.sin(self.heading)

        # UI
        self.phase.config(text=f"Phase: {self.phase_state}")
        self.altitude.config(text=f"Altitude: {int(self.alt)} ft")
        self.throttle.config(text=f"Throttle: {throttle:.1f}%")
        self.wind.config(text=f"Wind: {wind:.1f} km/h")
        self.range.config(text=f"Range: {range_km:.1f} km")
        self.fuel.config(text=f"Fuel: {self.fuel_remaining:.1f} L")

        if fuel_ratio < 0.2:
            self.warning.config(text="⚠ LOW FUEL")
        else:
            self.warning.config(text="")

        # Map
        self.map.delete_all_marker()
        self.map.set_marker(self.lat, self.lon, text="Aircraft")

        if self.range_polygon:
            self.range_polygon.delete()

        self.range_polygon = self.draw_range_circle(
            self.lat,
            self.lon,
            range_km
        )

        # Fuel burn
        self.fuel_remaining -= (burn / 3600) * self.speed_multiplier

        self.root.after(1000, self.update)


root = tk.Tk()
app = FlightUI(root)
root.mainloop()