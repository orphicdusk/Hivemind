import streamlit as st
import pandas as pd
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime
import os
from dotenv import load_dotenv
import plotly.express as px
import streamlit_authenticator as stauth
import yaml
from yaml.loader import SafeLoader
from simulation import run_tick  # Importing your engine
from universal_logic import process_csv # Importing the CSV logic

# Page Config
st.set_page_config(page_title="HiveMind Retail OS", layout="wide", page_icon="asset/icon.svg")
load_dotenv()

# --- HELPER: LOAD SVG LOGO ---
import base64
def get_icon_base64():
    try:
        with open("asset/icon.svg", "rb") as f:
            data = f.read()
            return base64.b64encode(data).decode()
    except:
        return None

icon_b64 = get_icon_base64()
if icon_b64:
    # Use reliable height alignment -> 2x Size Requested
    logo_html = f'<img src="data:image/svg+xml;base64,{icon_b64}" style="height: 96px; vertical-align: middle; margin-right: 15px;">'
else:
    logo_html = "🧠"

# --- CUSTOM CSS (The "Pro" UI) ---
def load_custom_css():
    st.markdown("""
        <style>
        /* [1] SEMANTIC COLOR SYSTEM & VARIABLES */
        :root {
            --color-bg-neutral: #0E1117;
            --color-bg-card: #262730;
            --color-border: #3E404D;
            --color-text-primary: #FFFFFF;
            --color-text-secondary: #B0B3C5;
            
            /* Semantic Colors */
            --color-brand: #4F8BF9;       /* Blue for actions/primary */
            --color-success: #00CC96;     /* Green for good formatting */
            --color-warning: #FFAA00;     /* Amber for warnings */
            --color-critical: #EF553B;    /* Red for errors/critical */
            
            /* Typography */
            --font-main: 'Oswald', sans-serif;
        }

        /* Import Font */
        @import url('https://fonts.googleapis.com/css2?family=Oswald:wght@200..700&display=swap');
        
        html, body, font, p, h1, h2, h3, h4, h5, h6, input, button, select, textarea, label, .stTextInput > label, .stButton > button  {
            font-family: var(--font-main) !important;
            color: var(--color-text-primary);
        }

        /* [2] GLOBAL CONTROL BAR (Sticky Top) */
        div[data-testid="stSidebar"] {
            display: none; /* Optional: Hide default sidebar if we move everything to top, but we keep it for now as "Admin" */
        }
        
        .global-control-bar {
            position: sticky;
            top: 0;
            z-index: 999;
            background-color: var(--color-bg-neutral);
            border-bottom: 1px solid var(--color-border);
            padding: 10px 0;
            margin-bottom: 20px;
        }

        /* [3] INVERTED PYRAMID KPI CARDS */
        /* Primary (Big) Cards */
        .kpi-card-primary {
            background-color: var(--color-bg-card);
            border: 1px solid var(--color-border);
            border-left: 5px solid var(--color-brand); /* Accent */
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        }
        
        /* Secondary (Small) Metric Containers */
        div[data-testid="stMetric"] {
            background-color: var(--color-bg-card);
            border: 1px solid var(--color-border);
            padding: 15px;
            border-radius: 8px;
            transition: all 0.2s ease-in-out;
        }
        
        div[data-testid="stMetric"]:hover {
            border-color: var(--color-brand);
            transform: translateY(-2px);
        }

        /* [4] DATA TABLES & TABS */
        .stTabs [data-baseweb="tab-list"] {
            gap: 10px;
            background-color: transparent;
        }

        .stTabs [data-baseweb="tab"] {
            height: 45px;
            background-color: var(--color-bg-card);
            border: 1px solid var(--color-border);
            border-radius: 6px;
            color: var(--color-text-secondary);
            font-weight: 600;
        }

        .stTabs [aria-selected="true"] {
            background-color: var(--color-brand) !important;
            color: #FFFFFF !important;
            border-color: var(--color-brand) !important;
        }
        
        /* [5] ACCESSIBILITY (Contrast) */
        div[data-testid="stMetricValue"] {
            color: var(--color-text-primary) !important;
            text-shadow: none !important;
        }
        
        p, label {
            color: var(--color-text-primary) !important;
        }
        
        /* Utilities */
        .text-success { color: var(--color-success); }
        .text-warning { color: var(--color-warning); }
        .text-critical { color: var(--color-critical); }
        
        </style>
    """, unsafe_allow_html=True)

# Call this function immediately
load_custom_css()

# --- AUTHENTICATION & SETUP ---
with open('config.yaml') as file:
    config = yaml.load(file, Loader=SafeLoader)

authenticator = stauth.Authenticate(
    config['credentials'],
    config['cookie']['name'],
    config['cookie']['key'],
    config['cookie']['expiry_days'],
    preauthorized=config['preauthorized']
)

# Initialize Session State for Authentication if not present (handled by library, but good for safety)
if 'authentication_status' not in st.session_state:
    st.session_state['authentication_status'] = None

# --- CUSTOM CSS FOR LOGIN (Glassmorphism) ---
# --- CUSTOM CSS FOR LOGIN (Glassmorphism) ---
# We inject this ONLY if not authenticated 
def inject_login_css():
    st.markdown("""
        <style>
        /* [1] BACKGROUND & LAYOUT */
        [data-testid="stAppViewContainer"] {
            background-color: #0E1117;
            background-image: radial-gradient(circle at 50% 50%, #1c2230 0%, #0E1117 100%);
        }
        
        [data-testid="stHeader"] {
            background: transparent;
        }
        
        /* [2] CENTERED GLASS CARD */
        /* Target the main container where the login form sits */
        div[data-testid="stVerticalBlock"] > div:has(div.stTextInput) {
            background: rgba(38, 39, 48, 0.6);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            padding: 40px;
            border-radius: 16px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            max-width: 450px;
            margin: auto;
            margin-top: 5vh; /* Adjusted top margin */
        }

        /* [3] TYPOGRAPHY (Login Header) */
        .login-header {
            color: #FFFFFF !important;
            font-family: 'Oswald', sans-serif;
            text-align: center;
            font-weight: 700;
            font-size: 32px;
            margin-bottom: 5px;
            margin-top: 0px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .login-subtitle {
            color: #B0B3C5;
            text-align: center;
            font-size: 14px;
            margin-bottom: 30px;
            font-family: 'Oswald', sans-serif;
        }

        /* [4] INPUT FIELDS */
        input.st-ai, input.st-ah {
            background-color: rgba(255, 255, 255, 0.05) !important;
            color: white !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 8px !important;
            height: 45px;
        }
        
        input.st-ai:focus, input.st-ah:focus {
            border-color: #4F8BF9 !important;
            box-shadow: 0 0 0 1px #4F8BF9 !important;
        }
        
        /* Labels */
        label, .stTextInput > label, p {
            color: #B0B3C5 !important;
            font-size: 13px !important;
            font-family: 'Oswald', sans-serif !important;
        }

        /* Input Text */
        input, .stTextInput input {
            font-family: 'Oswald', sans-serif !important;
        }

        /* [5] BUTTONS */
        div.stButton > button {
            background: linear-gradient(135deg, #4F8BF9 0%, #2D5CAA 100%);
            color: white;
            border: none;
            border-radius: 8px;
            height: 45px;
            font-weight: 600;
            letter-spacing: 0.5px;
            width: 100%;
            transition: all 0.3s ease;
        }
        
        div.stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(79, 139, 249, 0.4);
        }
        
        /* Error Messages */
        .stAlert {
            background-color: rgba(239, 85, 59, 0.1);
            border: 1px solid rgba(239, 85, 59, 0.2);
            color: #EF553B;
            border-radius: 8px;
        }
        </style>
    """, unsafe_allow_html=True)

# Determine if we are logged in or not
# authenticator.login() returns None in this version when rendering, 
# and sets st.session_state['authentication_status']

if not st.session_state['authentication_status']:
    inject_login_css()
    # TITLE RENDERING MOVED HERE - BEFORE THE FORM
    # Reuse the global logo_html we defined
    st.markdown(f'<div class="login-header">{logo_html} HiveMind</div>', unsafe_allow_html=True)
    st.markdown('<p class="login-subtitle">Neural Core Access</p>', unsafe_allow_html=True)

authenticator.login('main')

if st.session_state['authentication_status'] is False:
    st.error('Username/password is incorrect')
    st.stop()
elif st.session_state['authentication_status'] is None:
    st.warning('Please enter your credentials')
    st.stop()
elif st.session_state['authentication_status'] is True:
    # SUCCESS - We proceed to the app
    # Add a logout button to the sidebar
    with st.sidebar:
         authenticator.logout('Logout', 'main')
         st.write(f'Welcome *{st.session_state["name"]}*')


# --- GLOBAL CONTROL BAR (Sticky) ---
# Replaces old Sidebar for primary navigation
with st.container():
    st.markdown('<div class="global-control-bar">', unsafe_allow_html=True)
    col_brand, col_filter_date, col_filter_cat, col_action = st.columns([2, 2, 2, 2])
    
    with col_brand:
        # Use the global logo_html
        st.markdown(f"<h2 style='margin-top:0'>{logo_html} HiveMind</h2>", unsafe_allow_html=True)
        st.caption("v2.4.0 | Connected")
        
    with col_filter_date:
        filter_date = st.selectbox("Date Range", ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "All Time"], index=1)
        
    with col_filter_cat:
        # We need products loaded to show categories, but we can default to "All" first
        filter_category = st.empty() # Placeholder to key filled later
        
    with col_action:
        if st.button("⚡ TRIGGER SYSTEM TICK", type="primary", use_container_width=True):
             with st.spinner("Processing..."):
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                actions_count = loop.run_until_complete(run_tick())
                loop.close()
                st.toast(f"Tick Complete: {actions_count} actions.")
                
    st.markdown('</div>', unsafe_allow_html=True)

# --- DATA FETCHING (CRITICAL FOR TABS 1-4) ---
async def get_data():
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db
    
    # Fetch Products
    products = await db.products.find().to_list(100)
    df_products = pd.DataFrame(products)
    if not df_products.empty and '_id' in df_products.columns:
        df_products.drop(columns=['_id'], inplace=True)
    
    # Fetch Logs
    logs = await db.logs.find().sort("timestamp", -1).to_list(50)
    df_logs = pd.DataFrame(logs)
    if not df_logs.empty and '_id' in df_logs.columns:
        df_logs.drop(columns=['_id'], inplace=True)
        
    return df_products, df_logs

    return df_products, df_logs

# Run the async data fetch immediately on page load
try:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    df_products, df_logs = loop.run_until_complete(get_data())
    loop.close()
except Exception as e:
    st.error(f"Database Connection Failed: {e}")
    df_products = pd.DataFrame()
    df_logs = pd.DataFrame()

# --- POST-FETCH: FILL FILTERS ---
if not df_products.empty:
    cats = ["All Categories"] + list(df_products['category'].unique())
    selected_cat = filter_category.selectbox("Category Filter", cats)
    
    # APPLY FILTER
    if selected_cat != "All Categories":
        df_filtered = df_products[df_products['category'] == selected_cat]
    else:
        df_filtered = df_products
else:
    selected_cat = "All Categories"
    df_filtered = df_products

# --- KPI METRICS: THE INVERTED PYRAMID ---
st.markdown("### 🚀 Executive Overview")

# Calculate Top-Level Metrics
total_stock = df_filtered['stock'].sum() if not df_filtered.empty else 0
# Calculate trend (Mocking for now as we don't have historical snapshots)
stock_trend = "+12%" 

total_value = (df_filtered['stock'] * df_filtered['price']).sum() if not df_filtered.empty else 0
value_trend = "-5%" # Mock

# Top Tier (Big Cards)
c1, c2 = st.columns(2)

with c1:
    st.markdown(f"""
    <div class="kpi-card-primary">
        <h3 style="margin:0; color:var(--color-text-secondary); font-size:14px;">TOTAL INVENTORY VALUE</h3>
        <h1 style="margin:0; font-size:36px; color:var(--color-text-primary);">${total_value:,.0f}</h1>
        <p style="margin:0; font-size:12px;" class="text-warning">📉 {value_trend} (vs last 30 days)</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sparkline (Using Streamlit Area Chart as mini-graph)
    # We create dummy trend data because we lack granular history per minute
    chart_data = pd.DataFrame({'val': [100, 120, 110, 140, 130, 160, 150, 170]})
    st.area_chart(chart_data, height=50, color="#4F8BF9")

with c2:
    st.markdown(f"""
    <div class="kpi-card-primary" style="border-left-color: var(--color-success)">
        <h3 style="margin:0; color:var(--color-text-secondary); font-size:14px;">TOTAL UNITS MANAGED</h3>
        <h1 style="margin:0; font-size:36px; color:var(--color-text-primary);">{total_stock:,}</h1>
        <p style="margin:0; font-size:12px;" class="text-success">📈 {stock_trend} (vs last 30 days)</p>
    </div>
    """, unsafe_allow_html=True)
    
    chart_data_stock = pd.DataFrame({'val': [500, 520, 540, 530, 550, 580]})
    st.area_chart(chart_data_stock, height=50, color="#00CC96")


# Middle Tier (Secondary Metrics)
st.markdown("<br>", unsafe_allow_html=True) # Spacer

# Fix: Ensure daily_demand exists
if not df_filtered.empty and 'daily_demand' not in df_filtered.columns:
     df_filtered['daily_demand'] = 10 

low_stock_count = df_filtered[df_filtered['stock'] < (df_filtered['daily_demand'] * 5)].shape[0] if not df_filtered.empty else 0

row2_1, row2_2, row2_3, row2_4 = st.columns(4)

with row2_1:
    st.metric("Critical Restocks", low_stock_count, delta="needs attention", delta_color="inverse")
    
with row2_2:
    st.metric("Active Agents", "5", delta="All Online")

with row2_3:
    pending_count = 12 # Mock
    st.metric("Pending Approvals", pending_count, delta="Action Req")

# Spacer
st.markdown("---")

# Update this line to add "Inventory Manager"
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📊 Live Inventory", 
    "📜 Agent Neural Audit", 
    "📈 Analytics", 
    "🏗️ System Architecture",
    "📂 Universal CSV Analyst",
    "✅ Manager Approvals",
    "🛠️ Inventory Manager" # NEW TAB
])

# TAB 1: Live Inventory (Pro UI)
with tab1:
    col_header, col_refresh = st.columns([4, 1])
    with col_header:
        st.subheader("Real-Time Product Matrix")
    with col_refresh:
        if st.button("🔄 Refresh Data"):
            st.rerun()

    if not df_filtered.empty:
        # 1. Visual Distribution (Bar Chart) - Replaces Pie Charts
        st.markdown("##### 📦 Inventory Distribution")
        
        # Group by Category
        df_dist = df_filtered.groupby("category")[['stock', 'price']].sum().reset_index()
        
        fig_dist = px.bar(
            df_dist, x="category", y="stock", 
            title=None, 
            color="category",
            color_discrete_sequence=px.colors.qualitative.Pastel,
            template="plotly_dark"
        )
        fig_dist.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", 
            plot_bgcolor="rgba(0,0,0,0)", 
            margin=dict(t=0, b=0, l=0, r=0),
            height=200,
            showlegend=False
        )
        st.plotly_chart(fig_dist, use_container_width=True)
        
        # 2. Detailed Data Table
        # Create a view from FILTERED data
        df_view = df_filtered.copy()
        
        # Ensure daily_demand exists for safety
        if 'daily_demand' not in df_view.columns:
            df_view['daily_demand'] = 0 
            
        df_view['status'] = df_view.apply(lambda x: 'Critical' if x['stock'] < (x.get('daily_demand', 0)*5) else 'Healthy', axis=1)

        st.dataframe(
            df_view,
            column_config={
                "sku": "SKU Code",
                "name": "Product Name",
                "category": st.column_config.SelectboxColumn("Category"),
                "price": st.column_config.NumberColumn("Price", format="$%.2f"),
                "stock": st.column_config.ProgressColumn(
                    "Stock Level",
                    help="Current inventory relative to max capacity",
                    format="%d",
                    min_value=0,
                    max_value=int(max(df_filtered['stock'].max(), 100)),
                ),
                "daily_demand": st.column_config.LineChartColumn(
                    "Velocity Trend", y_min=0, y_max=50
                ),
                "status": st.column_config.TextColumn("Health Check"),
            },
            hide_index=True,
            use_container_width=True,
            height=500
        )
    else:
        st.warning("No product data found matching your filters. Try adjusting the Global Control Bar.")

# TAB 2: Agent Audit
with tab2:
    st.subheader("Explainable AI Decisions (Powered by Gemini)")
    if not df_logs.empty:
        for index, row in df_logs.iterrows():
            with st.expander(f"{row['timestamp'].strftime('%H:%M:%S')} | {row['agent']} | {row['sku']}"):
                st.write(f"**Action:** {row['action']}")
                st.info(f"🧠 **AI Reasoning:** {row['reasoning']}")
                st.caption(f"Details: {row['details']}")
    else:
        st.info("No agent actions recorded yet. Trigger a tick!")

# TAB 3: Analytics (The Crystal Ball)
with tab3:
    st.subheader("📈 Predictive Analytics Center")
    
    col_1, col_2 = st.columns([1, 3])
    
    with col_1:
        # Selector (Now respects global filter)
        # Fallback to all products if filter is too restrictive or empty
        available_skus = df_filtered['sku'].unique() if not df_filtered.empty else []
        if len(available_skus) == 0 and not df_products.empty:
             available_skus = df_products['sku'].unique()
             
        selected_sku_anal = st.selectbox("Select Product to Forecast", available_skus)
        
        # Display current stats for context
        if not df_products.empty and selected_sku_anal:
            # We look up in the FULL list just in case
            item_stats = df_products[df_products['sku'] == selected_sku_anal].iloc[0]
            st.metric("Current Stock", item_stats['stock'])
            st.caption(f"Category: {item_stats['category']}")
        
    with col_2:
        async def get_forecast_plot(sku):
            uri = os.getenv("MONGO_URI")
            client = AsyncIOMotorClient(uri)
            db = client.hivemind_db
            return await db.forecast_plots.find_one({"sku": sku})

        # Fetch existing plot data
        plot_doc = None
        if selected_sku_anal:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            plot_doc = loop.run_until_complete(get_forecast_plot(selected_sku_anal))
            loop.close()
        
        # --- THE FIX: ON-DEMAND GENERATION ---
        if not plot_doc and selected_sku_anal:
            st.info(f"No recent AI forecast found for {selected_sku_anal} (Item not critical).")
            
            if st.button(f"✨ Generate Forecast for {selected_sku_anal}", type="primary"):
                with st.spinner("Running Prophet Model on-demand..."):
                    # We replicate the forecasting logic here for the single item
                    from prophet import Prophet
                    import logging
                    logging.getLogger('cmdstanpy').setLevel(logging.WARNING)
                    logging.getLogger('prophet').setLevel(logging.WARNING)

                    async def generate_on_demand(sku):
                        uri = os.getenv("MONGO_URI")
                        client = AsyncIOMotorClient(uri)
                        db = client.hivemind_db
                        
                        # 1. Fetch History
                        history = await db.sales_history.find({"sku": sku}).sort("ds", 1).to_list(365)
                        if len(history) < 14:
                            return None
                        
                        # 2. Train Model
                        df = pd.DataFrame(history)
                        if 'ds' in df.columns:
                            df['ds'] = pd.to_datetime(df['ds']).dt.tz_localize(None)
                            
                        m = Prophet(seasonality_mode='multiplicative', daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=False, changepoint_prior_scale=0.1)
                        m.add_country_holidays(country_name='US')
                        m.fit(df)
                        
                        # 3. Predict
                        future = m.make_future_dataframe(periods=7)
                        forecast = m.predict(future)
                        
                        # 4. Save
                        forecast['ds'] = forecast['ds'].dt.to_pydatetime()
                        plot_data = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(67).to_dict('records')
                        
                        await db.forecast_plots.update_one(
                            {"sku": sku},
                            {"$set": {"plot_data": plot_data, "updated_at": datetime.now()}},
                            upsert=True
                        )
                        return True

                    # Run it
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    success = loop.run_until_complete(generate_on_demand(selected_sku_anal))
                    loop.close()
                    
                    if success:
                        st.success("Forecast generated!")
                        st.rerun()
                    else:
                        st.error("Insufficient historical data to generate forecast.")

        # If data exists (either existed before or we just generated it)
        if plot_doc:
            st.success(f"Displaying Neural Forecast for {selected_sku_anal}")
            plot_data = plot_doc['plot_data']
            df_plot = pd.DataFrame(plot_data)
            df_plot['ds'] = pd.to_datetime(df_plot['ds'])
            
            import plotly.graph_objects as go
            
            fig = go.Figure()
            
            # The Forecast Line
            fig.add_trace(go.Scatter(
                x=df_plot['ds'], y=df_plot['yhat'],
                mode='lines', name='AI Forecast',
                line=dict(color='#00CC96', width=3)
            ))
            
            # The Confidence Interval
            fig.add_trace(go.Scatter(
                x=df_plot['ds'], y=df_plot['yhat_upper'],
                mode='lines', marker=dict(color="#444"),
                line=dict(width=0), showlegend=False
            ))
            fig.add_trace(go.Scatter(
                x=df_plot['ds'], y=df_plot['yhat_lower'],
                mode='lines', marker=dict(color="#444"),
                line=dict(width=0), fill='tonexty',
                fillcolor='rgba(0, 204, 150, 0.2)', name='Confidence Interval'
            ))
            
            fig.add_vline(x=datetime.now().timestamp() * 1000, line_dash="dash", line_color="red", annotation_text="Today")
            fig.update_layout(title="Prophet Model Projection (Past & Future)", xaxis_title="Date", yaxis_title="Daily Demand")
            st.plotly_chart(fig, use_container_width=True)

# TAB 4: Architecture (Live Activity Monitor)
with tab4:
    st.subheader("Multi-Agent Orchestration Map (Live)")
    
    # 1. Determine Active Agents based on recent logs (last 30 seconds)
    active_agents = set()
    if not df_logs.empty:
        # Filter logs for the last 30 seconds
        recent_cutoff = pd.Timestamp.now() - pd.Timedelta(seconds=30)
        recent_logs = df_logs[df_logs['timestamp'] > recent_cutoff]
        if not recent_logs.empty:
            active_agents = set(recent_logs['agent'].unique())
            # If any agent is active, Coordinator and DB are active
            active_agents.add("Coordinator")
            active_agents.add("Database")
            active_agents.add("LLM")

    # 2. Define Colors based on activity
    # Inactive = Grey (#f0f2f6), Active = Green (#90ee90) or Gold (#ffd700)
    c_coord = "#ffd700" if "Coordinator" in active_agents else "#f0f2f6"
    c_db = "#90ee90" if "Database" in active_agents else "#f0f2f6"
    c_llm = "#e6e6fa" if "LLM" in active_agents else "#f0f2f6"
    
    c_monitor = "#90ee90" if "Monitoring" in active_agents else "#f0f2f6"
    c_forecast = "#90ee90" if "Forecasting" in active_agents else "#f0f2f6"
    c_replenish = "#90ee90" if "Replenishment" in active_agents else "#f0f2f6"

    # 3. Dynamic Graphviz String
    graph_code = f'''
    digraph {{
        rankdir=LR;
        node [shape=box style="filled,rounded" fontname="Helvetica" penwidth=2];
        edge [fontname="Helvetica" fontsize=10];
        
        # Infrastructure Nodes
        Coordinator [shape=hexagon fillcolor="{c_coord}" label="Orchestrator\n(Event Loop)"];
        DB [shape=cylinder fillcolor="{c_db}" label="MongoDB\n(Shared State)"];
        LLM [shape=ellipse fillcolor="{c_llm}" label="Gemini Brain\n(Reasoning)"];
        
        subgraph cluster_agents {{
            label = "Autonomous Agents";
            style=dashed;
            color=grey;
            
            Monitor [fillcolor="{c_monitor}" label="Monitoring Agent\n(Eyes)"];
            Forecast [fillcolor="{c_forecast}" label="Forecasting Agent\n(Prophet Core)"];
            Replenish [fillcolor="{c_replenish}" label="Replenishment Agent\n(Manager)"];
        }}
        
        # Edges (Connections)
        Coordinator -> Monitor [label="1. Trigger" style=dashed];
        Monitor -> DB [label="Read Stock"];
        Monitor -> Coordinator [label="Alerts"];
        
        Coordinator -> Forecast [label="2. Predict" style=dashed];
        Forecast -> DB [label="Read History"];
        Forecast -> LLM [label="Context"];
        
        Coordinator -> Replenish [label="3. Act" style=dashed];
        Replenish -> LLM [label="Explain"];
        Replenish -> DB [label="Write Order"];
    }}
    '''
    
    st.graphviz_chart(graph_code)
    
    # Legend
    st.caption("Nodes light up GREEN when active in the last 30 seconds.")
    if active_agents:
        st.success(f"⚡ System Active: {', '.join(active_agents)} processing data...")
    else:
        st.info("System Idle. Waiting for next tick.")

# TAB 5: Universal CSV
with tab5:
    st.header("🌍 Analyze Any Inventory File")
    st.markdown("Upload a CSV file to apply HiveMind's Multi-Agent logic to external data.")
    
    uploaded_file = st.file_uploader("Upload Inventory CSV", type=['csv'])
    
    if uploaded_file is not None:
        df_upload = pd.read_csv(uploaded_file)
        st.write("### 1. Data Preview")
        st.dataframe(df_upload.head(3))
        
        st.write("### 2. Map Your Columns")
        col1, col2, col3 = st.columns(3)
        with col1:
            sku_col = st.selectbox("Which column is the ID/SKU?", df_upload.columns, index=0)
        with col2:
            stock_col = st.selectbox("Which column is Current Stock?", df_upload.columns, index=1)
        with col3:
            demand_col = st.selectbox("Which column is Demand/Sales?", df_upload.columns, index=min(2, len(df_upload.columns)-1))
            
        if st.button("🚀 Run Agents on File", type="primary"):
            with st.spinner("Agents are analyzing your file row-by-row..."):
                col_map = {'sku': sku_col, 'stock': stock_col, 'demand': demand_col}
                
                # New event loop for CSV processing
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result_df = loop.run_until_complete(process_csv(df_upload, col_map))
                loop.close()
                
                st.success("Analysis Complete!")
                st.write("### 3. Agent Results")
                
                st.dataframe(
                    result_df.style.map(lambda x: 'background-color: #ffcccc' if x == "RESTOCK NEEDED" else '', subset=['Status'])
                )
                
                csv = result_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "📥 Download Processed Report",
                    csv,
                    "hivemind_analysis_report.csv",
                    "text/csv"
                )

                # TAB 6: Manager Approvals
with tab6:
    st.header("Human-in-the-Loop Control")
    st.markdown("The AI Agents propose actions. You have the final say.")
    
    # 1. Fetch Pending Orders
    # We need a synchronous wrapper for the button callbacks
    async def fetch_pending():
        uri = os.getenv("MONGO_URI")
        client = AsyncIOMotorClient(uri)
        db = client.hivemind_db
        return await db.pending_orders.find({"status": "PENDING"}).to_list(100)
        
    async def process_approval(order_id, sku, qty, approve=True):
        uri = os.getenv("MONGO_URI")
        client = AsyncIOMotorClient(uri)
        db = client.hivemind_db
        
        if approve:
            # 1. Update Stock
            await db.products.update_one({"sku": sku}, {"$inc": {"stock": qty}})
            # 2. Log Decision
            await db.logs.insert_one({
                "timestamp": datetime.now(),
                "agent": "Manager (Human)",
                "sku": sku,
                "action": "APPROVED_ORDER",
                "details": f"Manually approved {qty} units.",
                "reasoning": "Human oversight confirmed AI proposal."
            })
            # 3. Delete Pending
            await db.pending_orders.delete_one({"_id": order_id})
        else:
            # Reject
            await db.pending_orders.delete_one({"_id": order_id})
            await db.logs.insert_one({
                "timestamp": datetime.now(),
                "agent": "Manager (Human)",
                "sku": sku,
                "action": "REJECTED_ORDER",
                "details": f"Rejected request for {qty} units.",
                "reasoning": "Budget constraints or strategic override."
            })

    # Run Fetch
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    pending_orders = loop.run_until_complete(fetch_pending())
    
    if not pending_orders:
        st.success("✅ All clear! No pending requests.")
    else:
        st.warning(f"⚠️ {len(pending_orders)} Purchase Requests requires attention.")
        
        for order in pending_orders:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                with c1:
                    st.subheader(f"{order['sku']}")
                    st.caption(order['name'])
                with c2:
                    st.metric("Requesting", f"{order['order_qty']} units")
                with c3:
                    st.metric("Forecast", f"{order['forecast_qty']} units")
                with c4:
                    # Unique keys are needed for buttons in loops
                    if st.button("✅ Approve", key=f"app_{order['sku']}", type="primary"):
                        loop.run_until_complete(process_approval(order['_id'], order['sku'], order['order_qty'], True))
                        st.rerun()
                        
                    if st.button("❌ Deny", key=f"den_{order['sku']}"):
                        loop.run_until_complete(process_approval(order['_id'], order['sku'], order['order_qty'], False))
                        st.rerun()

                        # TAB 7: Inventory Manager (CRUD)
with tab7:
    st.header("🛠️ Inventory Operations")
    
    col_a, col_b = st.columns(2)
    
    # --- SECTION 1: ADD NEW PRODUCT ---
    with col_a:
        st.subheader("➕ Add New Product")
        with st.form("add_product_form", clear_on_submit=True):
            new_sku = st.text_input("SKU (Unique ID)", placeholder="SKU-999")
            new_name = st.text_input("Product Name", placeholder="Quantum Toaster")
            new_cat = st.selectbox("Category", ["Electronics", "Clothing", "Home", "Industrial"])
            new_price = st.number_input("Price ($)", min_value=0.0, step=0.01)
            new_stock = st.number_input("Initial Stock", min_value=0, step=1)
            
            submitted = st.form_submit_button("Add to Database")
            
            if submitted:
                # Async insert wrapper
                async def add_product():
                    uri = os.getenv("MONGO_URI")
                    client = AsyncIOMotorClient(uri)
                    db = client.hivemind_db
                    
                    # Check duplicate
                    exists = await db.products.find_one({"sku": new_sku})
                    if exists:
                        return False
                    
                    await db.products.insert_one({
                        "sku": new_sku,
                        "name": new_name,
                        "category": new_cat,
                        "price": new_price,
                        "stock": new_stock,
                        "supplier_lead_time": 2 # Default
                    })
                    return True

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                success = loop.run_until_complete(add_product())
                loop.close()
                
                if success:
                    st.success(f"✅ Successfully added {new_name}!")
                    st.rerun()
                else:
                    st.error(f"❌ Error: SKU {new_sku} already exists.")

    # --- SECTION 2: BULK IMPORT (CSV to DB) ---
    with col_b:
        st.subheader("📥 Bulk Import to DB")
        st.markdown("Upload a CSV to **permanently** add items to MongoDB (not just analyze).")
        
        import_file = st.file_uploader("Upload Inventory CSV", type=['csv'], key="bulk_import")
        
        if import_file:
            df_import = pd.read_csv(import_file)
            st.dataframe(df_import.head(3), height=100)
            
            if st.button("💾 Import Data", type="primary"):
                async def bulk_import(df):
                    uri = os.getenv("MONGO_URI")
                    client = AsyncIOMotorClient(uri)
                    db = client.hivemind_db
                    
                    # Convert DF to dict records
                    records = df.to_dict("records")
                    
                    # Upsert (Update if exists, Insert if new)
                    count = 0
                    for record in records:
                        # Ensure required fields exist, map if necessary
                        # Assuming CSV has columns: sku, name, stock
                        if 'sku' in record:
                            await db.products.update_one(
                                {"sku": record['sku']},
                                {"$set": record},
                                upsert=True
                            )
                            count += 1
                    return count

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                count = loop.run_until_complete(bulk_import(df_import))
                loop.close()
                st.success(f"✅ Processed {count} items into the database!")
                st.rerun()

    # --- SECTION 3: LIVE EDITOR ---
    st.divider()
    st.subheader("✏️ Quick Stock Adjustments")
    st.info("Edit values in the table below and their changes will be saved automatically.")
    
    # We use Streamlit's experimental data editor
    if not df_products.empty:
        # Create a copy for editing
        df_edit = df_products[['sku', 'name', 'stock', 'price']].copy()
        
        edited_df = st.data_editor(
            df_edit,
            key="inventory_editor",
            num_rows="dynamic",
            use_container_width=True,
            disabled=["sku"] # Lock SKU so they don't break links
        )
        
        # Save Button
        if st.button("💾 Save Changes"):
            async def save_edits(original, edited):
                uri = os.getenv("MONGO_URI")
                client = AsyncIOMotorClient(uri)
                db = client.hivemind_db
                
                changes = 0
                # Compare rows (Simplified: just update all matched SKUs)
                for index, row in edited.iterrows():
                    sku = row['sku']
                    new_stock = row['stock']
                    new_price = row['price']
                    
                    await db.products.update_one(
                        {"sku": sku},
                        {"$set": {"stock": new_stock, "price": new_price}}
                    )
                    changes += 1
                return changes

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            changes = loop.run_until_complete(save_edits(df_products, edited_df))
            loop.close()
            st.toast(f"✅ Saved {changes} records successfully!")