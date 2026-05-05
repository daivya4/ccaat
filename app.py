import streamlit as st
import pandas as pd
from pymongo import MongoClient
import os
import json
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from simple_salesforce import Salesforce
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

# Setup page configuration
st.set_page_config(page_title="Nexus CRM Analytics", page_icon="⚡", layout="wide")

# Inject Custom CSS for Premium Look
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    
    h1, h2, h3 {
        background: linear-gradient(90deg, #58a6ff, #bc8cff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700 !important;
    }
    
    [data-testid="stSidebar"] {
        background-color: #12161f;
        border-right: 1px solid #30363d;
    }
    
    .metric-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        transition: transform 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        border-color: #58a6ff;
    }
    
    .stButton>button {
        width: 100%;
        background: linear-gradient(45deg, #238636, #2ea043);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px;
        font-weight: 600;
        transition: 0.3s;
    }
    
    .stButton>button:hover {
        box-shadow: 0 0 15px rgba(46, 160, 67, 0.4);
        transform: scale(1.02);
    }
</style>
""", unsafe_allow_html=True)

# --- Database & Salesforce Connections ---

@st.cache_resource
def init_mongodb():
    mongo_uri = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    client = MongoClient(mongo_uri)
    return client

def get_salesforce_client(env_type="SaaS"):
    try:
        prefix = f"SF_{env_type.upper()}_"
        sf = Salesforce(
            username=os.getenv(f"{prefix}USERNAME"),
            password=os.getenv(f"{prefix}PASSWORD"),
            security_token=os.getenv(f"{prefix}SECURITY_TOKEN"),
            domain=os.getenv(f"{prefix}DOMAIN", "login")
        )
        return sf
    except Exception as e:
        st.sidebar.error(f"{env_type} Connection Failed: {e}")
        return None

# Initialize MongoDB
mongo_client = init_mongodb()
db = mongo_client['nexus_crm_db']
leads_col = db['leads']
opps_col = db['opportunities']

# --- Sidebar ---
st.sidebar.image("https://www.salesforce.com/news/wp-content/uploads/sites/3/2021/05/Salesforce-logo.jpg", width=100)
st.sidebar.title("Nexus CRM Hub")
menu = ["Dashboard Overview", "Lead Analysis", "Opportunity Funnel", "Data Sync & Config"]
choice = st.sidebar.selectbox("Navigation", menu)

# --- Helper Functions ---

def sync_salesforce_data(env_type="SaaS"):
    sf = get_salesforce_client(env_type)
    if not sf:
        return False
    
    with st.spinner(f"Syncing data from {env_type}..."):
        # Fetch Leads
        leads_data = sf.query_all("SELECT Id, Name, Company, Status, LeadSource, CreatedDate FROM Lead")
        leads_df = pd.DataFrame(leads_data['records']).drop(columns='attributes')
        leads_df['Environment'] = env_type
        # Update cache: remove old data for this environment and insert new
        leads_col.delete_many({"Environment": env_type})
        leads_col.insert_many(leads_df.to_dict('records'))
        
        # Fetch Opportunities
        opps_data = sf.query_all("SELECT Id, Name, Amount, StageName, Probability, CloseDate, CreatedDate FROM Opportunity")
        opps_df = pd.DataFrame(opps_data['records']).drop(columns='attributes')
        opps_df['Environment'] = env_type
        # Update cache: remove old data for this environment and insert new
        opps_col.delete_many({"Environment": env_type})
        opps_col.insert_many(opps_df.to_dict('records'))
        
    return True

def get_cached_data(collection):
    data = list(collection.find({}, {'_id': 0}))
    return pd.DataFrame(data)

# --- Pages ---

if choice == "Dashboard Overview":
    st.title("🚀 Sales Intelligence Dashboard")
    st.markdown("Real-time insights across your Salesforce SaaS & PaaS ecosystem.")
    
    leads_df = get_cached_data(leads_col)
    opps_df = get_cached_data(opps_col)
    
    if leads_df.empty or opps_df.empty:
        st.warning("No data found. Please go to 'Data Sync & Config' to connect your Salesforce instance.")
    else:
        # Top KPI Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Leads", len(leads_df))
        with col2:
            st.metric("Open Opportunities", len(opps_df[opps_df['StageName'] != 'Closed Won']))
        with col3:
            total_pipeline = opps_df['Amount'].fillna(0).sum()
            st.metric("Pipeline Value", f"${total_pipeline:,.0f}")
        with col4:
            win_rate = len(opps_df[opps_df['StageName'] == 'Closed Won']) / len(opps_df) * 100 if len(opps_df) > 0 else 0
            st.metric("Win Rate", f"{win_rate:.1f}%")
            
        st.markdown("---")
        
        c1, c2 = st.columns(2)
        
        with c1:
            st.subheader("Opportunity Stage Distribution")
            fig = px.pie(opps_df, names='StageName', values='Amount', hole=0.4, 
                         color_discrete_sequence=px.colors.sequential.RdBu)
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color="#e6edf3")
            st.plotly_chart(fig, use_container_width=True)
            
        with c2:
            st.subheader("Lead Sources")
            fig = px.bar(leads_df['LeadSource'].value_counts().reset_index(), x='index', y='LeadSource',
                         labels={'index': 'Source', 'LeadSource': 'Count'},
                         color='LeadSource', color_continuous_scale='Viridis')
            fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color="#e6edf3")
            st.plotly_chart(fig, use_container_width=True)

elif choice == "Lead Analysis":
    st.title("🎯 Lead Insights")
    leads_df = get_cached_data(leads_col)
    
    if not leads_df.empty:
        col1, col2 = st.columns([1, 2])
        with col1:
            st.markdown("#### Lead Status Breakdown")
            status_counts = leads_df['Status'].value_counts()
            st.dataframe(status_counts)
            
        with col2:
            fig = px.funnel_area(names=leads_df['Status'].value_counts().index, 
                                 values=leads_df['Status'].value_counts().values,
                                 title="Lead Conversion Pipeline")
            st.plotly_chart(fig, use_container_width=True)
            
        st.markdown("#### Recent Leads")
        st.dataframe(leads_df.sort_values('CreatedDate', ascending=False).head(10), use_container_width=True)

elif choice == "Opportunity Funnel":
    st.title("💰 Opportunity Pipeline")
    opps_df = get_cached_data(opps_col)
    
    if not opps_df.empty:
        opps_df['Amount'] = opps_df['Amount'].fillna(0)
        
        st.markdown("#### Pipeline Value by Stage")
        fig = px.funnel(opps_df.groupby('StageName')['Amount'].sum().reset_index().sort_values('Amount', ascending=False), 
                        y='StageName', x='Amount', color='StageName')
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("#### Opportunity Details")
        st.dataframe(opps_df, use_container_width=True)

elif choice == "Data Sync & Config":
    st.title("⚙️ System Configuration")
    
    st.subheader("1. Salesforce Multi-Environment Sync")
    st.info("Ensure your environment variables for both SaaS and PaaS are set in `.env`.")
    
    target_env = st.radio("Select Target Environment:", ["SaaS", "PaaS"], horizontal=True)
    
    col1, col2 = st.columns(2)
    prefix = f"SF_{target_env.upper()}_"
    with col1:
        st.text_input(f"{target_env} Username", value=os.getenv(f"{prefix}USERNAME", ""), disabled=True)
        st.text_input(f"{target_env} Domain", value=os.getenv(f"{prefix}DOMAIN", "login"), disabled=True)
    with col2:
        st.text_input(f"{target_env} Security Token", value="********", type="password", disabled=True)
        if st.button(f"🔄 Sync {target_env} Data"):
            if sync_salesforce_data(target_env):
                st.success(f"Successfully synced {target_env} Leads and Opportunities!")
                st.balloons()
            else:
                st.error(f"Sync failed for {target_env}. Check credentials in .env.")

    if st.button("🧪 Load Mock Data for Demo"):
        with st.spinner("Generating mock data..."):
            mock_leads = [
                {"Name": "John Doe", "Company": "TechCorp", "Status": "Open", "LeadSource": "Web", "CreatedDate": datetime.now().isoformat(), "Environment": "SaaS"},
                {"Name": "Jane Smith", "Company": "Innovate", "Status": "Qualified", "LeadSource": "Referral", "CreatedDate": datetime.now().isoformat(), "Environment": "PaaS"},
                {"Name": "Bob Brown", "Company": "DataViz", "Status": "Closed - Converted", "LeadSource": "Event", "CreatedDate": datetime.now().isoformat(), "Environment": "SaaS"}
            ]
            mock_opps = [
                {"Name": "Enterprise License", "Amount": 50000, "StageName": "Prospecting", "Probability": 10, "CreatedDate": datetime.now().isoformat(), "Environment": "SaaS"},
                {"Name": "Cloud Migration", "Amount": 120000, "StageName": "Value Proposition", "Probability": 50, "CreatedDate": datetime.now().isoformat(), "Environment": "PaaS"},
                {"Name": "Professional Services", "Amount": 30000, "StageName": "Closed Won", "Probability": 100, "CreatedDate": datetime.now().isoformat(), "Environment": "PaaS"}
            ]
            leads_col.delete_many({})
            leads_col.insert_many(mock_leads)
            opps_col.delete_many({})
            opps_col.insert_many(mock_opps)
            st.success("Mock data loaded for both environments!")
            st.balloons()

    st.markdown("---")
    st.subheader("2. EC2 Instance Info")
    st.write("This application is optimized for deployment on AWS EC2.")
    st.code("""
# Deployment Steps for EC2:
1. SSH into your instance: ssh -i key.pem ec2-user@your-ip
2. Install Docker: sudo yum install docker -y && sudo service docker start
3. Clone repository: git clone <repo-url>
4. Run with Docker Compose: docker-compose up -d
5. Open Port 8501 in Security Groups.
    """, language="bash")
    
    st.subheader("3. MongoDB Status")
    try:
        mongo_client.admin.command('ping')
        st.success("MongoDB Connection: ACTIVE")
    except:
        st.error("MongoDB Connection: INACTIVE")
