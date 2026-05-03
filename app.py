import streamlit as st
import numpy as np
import datetime
import pytz
from geopy.geocoders import Nominatim
import astropy.units as u
from astropy.time import Time
from astropy.coordinates import EarthLocation, SkyCoord, AltAz
from astroplan import Observer, FixedTarget, observability_table, AltitudeConstraint, AtNightConstraint, MoonSeparationConstraint, is_observable
from astroplan.plots import plot_altitude
import matplotlib.pyplot as plt
from astroplan import moon_illumination
from fpdf import FPDF
import tempfile
import base64

# Page Config
st.set_page_config(page_title="DSO Planner", layout="wide")
st.title("Deep-Sky Object Planner")
st.markdown("Plan your astrophotography sessions by calculating observability and tracking altitude curves.")

# Sidebar inputs
st.sidebar.header("Observation Parameters")
city_input = st.sidebar.text_input("City Location", value="Nagoya, Japan")
obs_date = st.sidebar.date_input("Date", datetime.date.today())
focal_length = st.sidebar.number_input("Telescope Focal Length (mm)", min_value=10, max_value=5000, value=500)
sensor_w = st.sidebar.number_input("Sensor Width (mm)", min_value=1.0, max_value=100.0, value=23.5)
sensor_h = st.sidebar.number_input("Sensor Height (mm)", min_value=1.0, max_value=100.0, value=15.6)
min_alt = st.sidebar.slider("Target Minimum Altitude (°)", min_value=10, max_value=90, value=30)
moon_sep = st.sidebar.slider("Minimum Moon Separation (°)", min_value=0, max_value=180, value=30)

@st.cache_data(ttl=3600)
def geocode_location(city):
    try:
        geolocator = Nominatim(user_agent="dso_planner_app")
        location = geolocator.geocode(city)
        if location:
            return location.latitude, location.longitude, location.address
    except Exception as e:
        return None
    return None

@st.cache_data
def get_messier_catalog():
    # Simple subset of popular Messier objects for demonstration, 
    # instead of loading the full catalog which might require astroquery or large downloads.
    # Coordinates in RA/Dec (J2000)
    messier_data = {
        'M1 (Crab Nebula)': ('05h34m31.94s', '+22d00m52.2s'),
        'M8 (Lagoon Nebula)': ('18h03m37s', '-24d23m12s'),
        'M13 (Hercules Cluster)': ('16h41m41.24s', '+36d27m35.5s'),
        'M16 (Eagle Nebula)': ('18h18m48s', '-13d49m00s'),
        'M20 (Trifid Nebula)': ('18h02m23s', '-22d54m00s'),
        'M27 (Dumbbell Nebula)': ('19h59m36.340s', '+22d43m16.09s'),
        'M31 (Andromeda Galaxy)': ('00h42m44.3s', '+41d16m09s'),
        'M33 (Triangulum Galaxy)': ('01h33m50.9s', '+30d39m36s'),
        'M42 (Orion Nebula)': ('05h35m17.3s', '-05d23m28s'),
        'M45 (Pleiades)': ('03h47m24s', '+24d07m00s'),
        'M51 (Whirlpool Galaxy)': ('13h29m52.7s', '+47d11m43s'),
        'M57 (Ring Nebula)': ('18h53m35.079s', '+33d01m45.03s'),
        'M81 (Bode\'s Galaxy)': ('09h55m33.17s', '+69d03m55s'),
        'M82 (Cigar Galaxy)': ('09h55m52.2s', '+69d40m47s'),
        'M101 (Pinwheel Galaxy)': ('14h03m12.51s', '+54d20m56.7s'),
        'M104 (Sombrero Galaxy)': ('12h39m59.4s', '-11d37m23s')
    }
    targets = []
    for name, (ra, dec) in messier_data.items():
        coord = SkyCoord(ra, dec, frame='icrs')
        targets.append(FixedTarget(coord=coord, name=name))
    return targets

loc_data = geocode_location(city_input)

if not loc_data:
    st.error(f"Could not find location for '{city_input}'. Please try a different city name.")
else:
    lat, lon, address = loc_data
    st.success(f"Location resolved: {address} ({lat:.4f}, {lon:.4f})")
    
    # Observer Setup
    earth_loc = EarthLocation(lat=lat*u.deg, lon=lon*u.deg, height=0*u.m)
    # Estimate timezone based on longitude roughly, or just use UTC for planning
    observer = Observer(location=earth_loc, name="User", timezone="UTC")
    
    # Time Setup
    # Calculate local noon to find the upcoming sunset and sunrise
    utc_offset = lon / 15.0 * u.hour
    obs_midnight = Time(f"{obs_date} 00:00:00") - utc_offset
    obs_noon = obs_midnight + 12 * u.hour
    
    sunset = observer.sun_set_time(obs_noon, which='next')
    sunrise = observer.sun_rise_time(sunset, which='next')
    
    # Moon Info
    moon_illum = moon_illumination(sunset)
    st.info(f"Moon Illumination: {moon_illum*100:.1f}%")
    if moon_illum > 0.7:
        st.warning("High moon illumination tonight. Broadband imaging may be heavily affected.")
    
    # Load Targets
    targets = get_messier_catalog()
    
    # Constraints
    constraints = [
        AltitudeConstraint(min=min_alt*u.deg),
        AtNightConstraint.twilight_astronomical(),
        MoonSeparationConstraint(min=moon_sep*u.deg)
    ]
    
    st.subheader(f"Observability for Night of {obs_date}")
    with st.spinner("Calculating observability..."):
        # Calculate observability
        # For simplicity, we just use the observability_table directly
        obs_table = observability_table(constraints, observer, targets, time_range=[sunset, sunrise])
        
        # Filter to only observable targets
        observable_targets_names = [row['target name'] for row in obs_table if row['ever observable']]
        
        if not observable_targets_names:
            st.warning("No targets meet your constraints tonight. Try lowering the minimum altitude or moon separation.")
        else:
            # Get actual target objects
            observable_targets = [t for t in targets if t.name in observable_targets_names]
            
            # Show Table
            st.dataframe(obs_table[obs_table['ever observable'] == True].to_pandas()[['target name', 'ever observable', 'fraction of time observable']])
            
            # Limit to top 10 for plotting to avoid clutter
            plot_targets = observable_targets[:10]
            
            # Plot Altitude Curves
            st.subheader("Altitude Curves (Top 10)")
            fig, ax = plt.subplots(figsize=(10, 5))
            time_grid = sunset + (sunrise - sunset) * np.linspace(0, 1, 100)
            
            for t in plot_targets:
                plot_altitude(t, observer, time_grid, ax=ax, style_kwargs={'alpha': 0.7})
            
            ax.axhline(min_alt, color='r', linestyle='--', label='Min Alt Constraint')
            ax.legend(loc='upper right', bbox_to_anchor=(1.25, 1))
            plt.tight_layout()
            st.pyplot(fig)
            
            # FOV Calculation
            st.subheader("Equipment FOV Calculation")
            fov_w = 57.3 * (sensor_w / focal_length)
            fov_h = 57.3 * (sensor_h / focal_length)
            st.write(f"**Field of View**: {fov_w:.2f}° x {fov_h:.2f}°")
            
            # Simple FOV visualizer
            fig_fov, ax_fov = plt.subplots(figsize=(5, 5))
            ax_fov.set_xlim(-2, 2)
            ax_fov.set_ylim(-2, 2)
            rect = plt.Rectangle((-fov_w/2, -fov_h/2), fov_w, fov_h, fill=False, edgecolor='cyan', linewidth=2)
            ax_fov.add_patch(rect)
            ax_fov.set_facecolor('black')
            ax_fov.set_title("Relative FOV Reference (2° x 2° Grid)")
            ax_fov.set_xlabel("Degrees")
            ax_fov.set_ylabel("Degrees")
            ax_fov.grid(color='gray', linestyle=':', linewidth=0.5)
            st.pyplot(fig_fov)
            
            # PDF Export
            st.subheader("Export Plan")
            
            def create_pdf():
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", size=16, style='B')
                pdf.cell(200, 10, txt="Deep-Sky Imaging Plan", ln=1, align='C')
                
                pdf.set_font("Arial", size=12)
                pdf.cell(200, 10, txt=f"Location: {address}", ln=1)
                pdf.cell(200, 10, txt=f"Date: {obs_date}", ln=1)
                pdf.cell(200, 10, txt=f"Moon Illumination: {moon_illum*100:.1f}%", ln=1)
                pdf.cell(200, 10, txt=f"FOV: {fov_w:.2f} x {fov_h:.2f} degrees", ln=1)
                
                pdf.ln(10)
                pdf.set_font("Arial", size=14, style='B')
                pdf.cell(200, 10, txt="Observable Targets:", ln=1)
                
                pdf.set_font("Arial", size=12)
                for t in observable_targets_names:
                    pdf.cell(200, 10, txt=f"- {t}", ln=1)
                    
                # Save to a temporary file
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
                pdf.output(temp_file.name)
                return temp_file.name
                
            if st.button("Generate Session Plan PDF"):
                pdf_path = create_pdf()
                with open(pdf_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode()
                    href = f'<a href="data:application/pdf;base64,{b64}" download="session_plan.pdf">Download PDF</a>'
                    st.markdown(href, unsafe_allow_html=True)
