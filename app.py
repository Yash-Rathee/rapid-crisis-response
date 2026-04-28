import streamlit as st
import folium
from folium.plugins import HeatMap
from streamlit_folium import folium_static
import random
import time
import math
from datetime import datetime, timedelta
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="Rapid Crisis Response System",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main {
        background-color: #f0f2f6;
    }
    .stAlert {
        padding: 1rem;
        border-radius: 0.5rem;
    }
    h1 {
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
    }
    h2 {
        color: #2c3e50;
        border-bottom: 3px solid #3498db;
        padding-bottom: 0.5rem;
    }
    h3 {
        color: #34495e;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 1rem;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .emergency-card {
        background: white;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #e74c3c;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .responder-card {
        background: white;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #27ae60;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(90deg, #ff6b6b 0%, #ee5a6f 100%);
        color: white;
        font-weight: bold;
        padding: 0.75rem;
        border-radius: 0.5rem;
        border: none;
        font-size: 1.1rem;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'emergencies' not in st.session_state:
    st.session_state.emergencies = []
if 'total_emergencies' not in st.session_state:
    st.session_state.total_emergencies = 0
if 'active_responders' not in st.session_state:
    st.session_state.active_responders = 0

# Mock responders database
RESPONDERS = [
    {"id": 1, "name": "Ambulance Alpha", "type": "medical", "lat": 28.7041, "lon": 77.1025, "status": "available"},
    {"id": 2, "name": "Ambulance Beta", "type": "medical", "lat": 28.6139, "lon": 77.2090, "status": "available"},
    {"id": 3, "name": "Fire Station North", "type": "fire", "lat": 28.7500, "lon": 77.1500, "status": "available"},
    {"id": 4, "name": "Fire Station South", "type": "fire", "lat": 28.5500, "lon": 77.2500, "status": "available"},
    {"id": 5, "name": "Police Unit 101", "type": "crime", "lat": 28.6800, "lon": 77.1700, "status": "available"},
    {"id": 6, "name": "Police Unit 202", "type": "crime", "lat": 28.6200, "lon": 77.2200, "status": "available"},
    {"id": 7, "name": "Rescue Team Delta", "type": "accident", "lat": 28.6500, "lon": 77.1800, "status": "available"},
    {"id": 8, "name": "Emergency Unit Gamma", "type": "medical", "lat": 28.5800, "lon": 77.1900, "status": "available"},
    {"id": 9, "name": "Fire Brigade East", "type": "fire", "lat": 28.6700, "lon": 77.2800, "status": "available"},
    {"id": 10, "name": "Police Rapid Response", "type": "crime", "lat": 28.7200, "lon": 77.2100, "status": "available"},
]

# Emergency type to responder type mapping
EMERGENCY_RESPONDER_MAP = {
    "Medical Emergency": "medical",
    "Fire Emergency": "fire",
    "Accident": "accident",
    "Crime/Violence": "crime"
}

# Severity colors
SEVERITY_COLORS = {
    "Low": "#27ae60",
    "Medium": "#f39c12",
    "High": "#e74c3c"
}

# Icons for emergency types
EMERGENCY_ICONS = {
    "Medical Emergency": "🚑",
    "Fire Emergency": "🚒",
    "Accident": "🚧",
    "Crime/Violence": "🚔"
}

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two points using Haversine formula (in km)"""
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c

def find_nearest_responder(emergency_lat, emergency_lon, emergency_type, severity):
    responder_type = EMERGENCY_RESPONDER_MAP.get(emergency_type)

    matching_responders = [
        r for r in RESPONDERS if r['type'] == responder_type and r['status'] == 'available'
    ]

    if not matching_responders:
        return None

    severity_weight_map = {
        "Low": 5,
        "Medium": 2,
        "High": 0
    }

    for responder in matching_responders:
        distance = haversine_distance(
            emergency_lat, emergency_lon,
            responder['lat'], responder['lon']
        )
        score = distance + severity_weight_map[severity]
        responder['distance'] = distance
        responder['score'] = score

    matching_responders.sort(key=lambda x: x['score'])
    return matching_responders[0]

def estimate_arrival_time(distance, severity):
    speed_map = {
        "Low": 30,
        "Medium": 40,
        "High": 60
    }

    speed = speed_map[severity]
    return round((distance / speed) * 60, 1)

def create_map(emergency_lat, emergency_lon, responder_lat, responder_lon, emergency_type, severity):
    """Create a Folium map with emergency and responder locations"""
    # Center map between emergency and responder
    center_lat = (emergency_lat + responder_lat) / 2
    center_lon = (emergency_lon + responder_lon) / 2
    
    # Create map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles='OpenStreetMap'
    )
    
    # Add emergency marker (red)
    folium.Marker(
        [emergency_lat, emergency_lon],
        popup=f"<b>Emergency Location</b><br>Type: {emergency_type}<br>Severity: {severity}",
        tooltip="Emergency Location",
        icon=folium.Icon(color='red', icon='exclamation-triangle', prefix='fa')
    ).add_to(m)
    
    # Add responder marker (green)
    folium.Marker(
        [responder_lat, responder_lon],
        popup="<b>Responder Location</b>",
        tooltip="Responder",
        icon=folium.Icon(color='green', icon='ambulance', prefix='fa')
    ).add_to(m)
    
    # Add route line
    folium.PolyLine(
        locations=[[emergency_lat, emergency_lon], [responder_lat, responder_lon]],
        color=SEVERITY_COLORS[severity],
        weight=4,
        opacity=0.8,
        popup="Route"
    ).add_to(m)
    
    # Add circle around emergency (radius based on severity)
    radius_map = {"Low": 500, "Medium": 1000, "High": 1500}
    folium.Circle(
        [emergency_lat, emergency_lon],
        radius=radius_map[severity],
        color=SEVERITY_COLORS[severity],
        fill=True,
        fillOpacity=0.2
    ).add_to(m)
    
    if st.session_state.emergencies:
        heat_data = [
            [e['emergency_lat'], e['emergency_lon']]
            for e in st.session_state.emergencies
        ]
        HeatMap(heat_data).add_to(m)

    return m

def move_towards(src_lat, src_lon, dest_lat, dest_lon):
    return (
        src_lat + (dest_lat - src_lat) * 0.3,
        src_lon + (dest_lon - src_lon) * 0.3
    )

def generate_random_location():
    demo_locations = [
        (28.7041, 77.1025),  # North Delhi
        (28.6139, 77.2090),  # Central Delhi
        (28.5355, 77.3910),  # Noida
        (28.4595, 77.0266),  # Gurgaon
        (28.6692, 77.4538),  # Ghaziabad
    ]
    return random.choice(demo_locations)

# Main App
st.title("🚨 Rapid Crisis Response System")
st.success("🟢 System Operational | All Units Active")
st.markdown("### Emergency Response and Coordination Platform")

col_sim1, col_sim2 = st.columns([3,1])
with col_sim2:
    if st.button("⚡ Simulate Emergency"):
        lat, lon = generate_random_location()
        fake_type = random.choice(list(EMERGENCY_RESPONDER_MAP.keys()))
        fake_severity = random.choice(["Low", "Medium", "High"])
        
        responder = find_nearest_responder(lat, lon, fake_type, fake_severity)
        
        if responder:
            distance = responder['distance']
            eta = estimate_arrival_time(distance, fake_severity)

            st.session_state.emergencies.append({
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'type': fake_type,
                'severity': fake_severity,
                'emergency_lat': lat,
                'emergency_lon': lon,
                'responder': responder['name'],
                'responder_lat': responder['lat'],
                'responder_lon': responder['lon'],
                'distance': round(distance, 2),
                'eta': eta
            })
            st.session_state.total_emergencies += 1
            st.session_state.active_responders += 1
            st.rerun()

# Sidebar for emergency reporting
st.sidebar.header("📍 Report Emergency")
st.sidebar.markdown("---")

with st.sidebar.form("emergency_form"):
    emergency_type = st.selectbox(
        "Emergency Type",
        ["Medical Emergency", "Fire Emergency", "Accident", "Crime/Violence"]
    )
    
    severity = st.selectbox(
        "Severity Level",
        ["Low", "Medium", "High"]
    )
    
    location_mode = st.radio(
        "Location Input",
        ["Auto-Generate", "Manual Entry"]
    )
    
    if location_mode == "Manual Entry":
        col1, col2 = st.columns(2)
        with col1:
            user_lat = st.number_input("Latitude", value=28.6519, format="%.4f")
        with col2:
            user_lon = st.number_input("Longitude", value=77.2315, format="%.4f")
    else:
        user_lat, user_lon = None, None
    
    submitted = st.form_submit_button("🚨 Report Emergency", use_container_width=True)

# Main content area
tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "🗺️ Live Map", "📋 Emergency Logs"])

with tab1:
    # Dashboard metrics
    st.markdown("## Dashboard Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <h2 style="color: white; margin: 0;">🚨 {st.session_state.total_emergencies}</h2>
                <p style="margin: 0; opacity: 0.9;">Total Emergencies</p>
            </div>
        """, unsafe_allow_html=True)
    
    with col2:
        available_responders = len([r for r in RESPONDERS if r['status'] == 'available'])
        st.markdown(f"""
            <div class="metric-card" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">
                <h2 style="color: white; margin: 0;">✅ {available_responders}</h2>
                <p style="margin: 0; opacity: 0.9;">Available Responders</p>
            </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
            <div class="metric-card" style="background: linear-gradient(135deg, #ee0979 0%, #ff6a00 100%);">
                <h2 style="color: white; margin: 0;">🔥 {st.session_state.active_responders}</h2>
                <p style="margin: 0; opacity: 0.9;">Active Responses</p>
            </div>
        """, unsafe_allow_html=True)
    
    with col4:
        avg_response = "2.5 min" if st.session_state.emergencies else "N/A"
        st.markdown(f"""
            <div class="metric-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                <h2 style="color: white; margin: 0;">⏱️ {avg_response}</h2>
                <p style="margin: 0; opacity: 0.9;">Avg Response Time</p>
            </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Recent emergencies
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📝 Recent Emergencies")
        if st.session_state.emergencies:
            for emergency in st.session_state.emergencies[-5:][::-1]:
                priority = "🚨 CRITICAL" if emergency['severity'] == "High" else \
                            "⚠️ Moderate" if emergency['severity'] == "Medium" else \
                            "ℹ️ Low"
                st.markdown(f"""
                    <div class="emergency-card">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <h4 style="margin: 0; color: #2c3e50;">{EMERGENCY_ICONS[emergency['type']]} {emergency['type']}</h4>
                                <p style="margin: 0.25rem 0; color: #7f8c8d;">Severity: <span style="color: {SEVERITY_COLORS[emergency['severity']]}; font-weight: bold;">{emergency['severity']}</span></p>
                                <p style="margin: 0; color: #95a5a6; font-size: 0.9rem;">{emergency['timestamp']}</p>
                            </div>
                            <div style="text-align: right;">
                                <p style="margin: 0; font-weight: bold; color: #27ae60;">{emergency['responder']}</p>
                                <p style="margin: 0; color: #7f8c8d; font-size: 0.9rem;">{emergency['distance']} km away</p>
                            </div>
                        </div>
                    </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No emergencies reported yet.")
    
    with col2:
        st.markdown("### 🚑 Active Responders")
        responder_types = {"medical": "🚑", "fire": "🚒", "accident": "🚧", "crime": "🚔"}
        for responder in RESPONDERS[:5]:
            status_color = "#27ae60" if responder['status'] == 'available' else "#e74c3c"
            st.markdown(f"""
                <div class="responder-card">
                    <h4 style="margin: 0; color: #2c3e50;">{responder_types[responder['type']]} {responder['name']}</h4>
                    <p style="margin: 0.25rem 0; color: {status_color}; font-weight: bold;">● {responder['status'].upper()}</p>
                </div>
            """, unsafe_allow_html=True)

with tab2:
    st.markdown("## 🗺️ Live Emergency Map")
    
    if st.session_state.emergencies:
        latest = st.session_state.emergencies[-1]
        
        # Display emergency details
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.success(f"### ✅ Responder Dispatched!")
            st.info(f"""
                **Emergency Type:** {EMERGENCY_ICONS[latest['type']]} {latest['type']}  
                **Severity:** {latest['severity']}  
                **Location:** {latest['emergency_lat']:.4f}, {latest['emergency_lon']:.4f}
            """)
        
        with col2:
            st.success(f"### 🚑 {latest['responder']}")
            st.info(f"""
                **Distance:** {latest['distance']} km  
                **ETA:** {latest['eta']} minutes  
                **Status:** Responding
            """)
        
        # Display map
        moving_lat, moving_lon = move_towards(
            latest['responder_lat'],
            latest['responder_lon'],
            latest['emergency_lat'],
            latest['emergency_lon']
        )

        map_obj = create_map(
            latest['emergency_lat'],
            latest['emergency_lon'],
            moving_lat,
            moving_lon,
            latest['type'],
            latest['severity']
        )
        folium_static(map_obj, width=1200, height=500)
    else:
        st.info("📍 No active emergencies. Report an emergency to see live map tracking.")
        # Show default map
        default_map = folium.Map(location=[28.6519, 77.2315], zoom_start=11)
        for responder in RESPONDERS:
            folium.Marker(
                [responder['lat'], responder['lon']],
                popup=f"<b>{responder['name']}</b>",
                icon=folium.Icon(color='blue', icon='info-sign')
            ).add_to(default_map)
        folium_static(default_map, width=1200, height=500)

with tab3:
    st.markdown("## 📋 Emergency Logs")
    
    if st.session_state.emergencies:
        df = pd.DataFrame(st.session_state.emergencies)
        df = df[['timestamp', 'type', 'severity', 'responder', 'distance', 'eta']]
        df.columns = ['Timestamp', 'Emergency Type', 'Severity', 'Responder', 'Distance (km)', 'ETA (min)']
        
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Statistics
        st.markdown("### 📈 Statistics")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            emergency_counts = df['Emergency Type'].value_counts()
            st.bar_chart(emergency_counts)
            st.caption("Emergencies by Type")
        
        with col2:
            severity_counts = df['Severity'].value_counts()
            st.bar_chart(severity_counts)
            st.caption("Emergencies by Severity")
        
        with col3:
            avg_distance = df['Distance (km)'].mean()
            avg_eta = df['ETA (min)'].mean()
            st.metric("Avg Distance", f"{avg_distance:.2f} km")
            st.metric("Avg ETA", f"{avg_eta:.1f} min")
    else:
        st.info("No emergency logs available yet.")

# Handle form submission
if submitted:
    # Generate or use provided location
    if location_mode == "Auto-Generate":
        emergency_lat, emergency_lon = generate_random_location()
    else:
        emergency_lat, emergency_lon = user_lat, user_lon
    
    # Find nearest responder
    responder = find_nearest_responder(emergency_lat, emergency_lon, emergency_type, severity)
    
    if responder:
        distance = responder['distance']
        eta = estimate_arrival_time(distance, severity)
        
        # Create emergency record
        emergency_record = {
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'type': emergency_type,
            'severity': severity,
            'emergency_lat': emergency_lat,
            'emergency_lon': emergency_lon,
            'responder': responder['name'],
            'responder_lat': responder['lat'],
            'responder_lon': responder['lon'],
            'distance': round(distance, 2),
            'eta': eta
        }
        
        # Update session state
        st.session_state.emergencies.append(emergency_record)
        st.session_state.total_emergencies += 1
        st.session_state.active_responders += 1
        
        # Show success message
        st.sidebar.success(f"✅ Emergency reported successfully!")
        st.sidebar.info(f"🚑 **{responder['name']}** dispatched!\n\nETA: {eta} minutes")
        
        # Auto-refresh to show on map
        st.rerun()
    else:
        st.sidebar.error("❌ No available responders for this emergency type!")

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: #7f8c8d; padding: 1rem;'>
        <p>🚨 Rapid Crisis Response System | Built for Hackathon Demo | Mock Data for Demonstration</p>
    </div>
""", unsafe_allow_html=True)