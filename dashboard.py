import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from google.cloud import bigquery
from google.oauth2 import service_account

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(page_title="Olist Executive Dashboard", layout="wide")
st.title("🇧🇷 Brazilian E-Commerce Executive Dashboard")
st.markdown("### Strategic View: Sales, Logistics, and Customer Satisfaction")

# --- 2. SETUP & AUTHENTICATION ---
# UPDATE THESE TO MATCH YOUR EXACT FILE/PROJECT
KEY_FILE = 'project2-dsai-6735d0357b0c.json'
PROJECT_ID = 'project2-dsai'
DATASET = 'olist_raw_analytics'

@st.cache_resource
def get_client():
    """Establishes the BigQuery connection using the Service Account."""
    try:
        credentials = service_account.Credentials.from_service_account_file(
            KEY_FILE, scopes=["https://www.googleapis.com/auth/cloud-platform"]
        )
        return bigquery.Client(credentials=credentials, project=credentials.project_id)
    except Exception as e:
        st.error(f"🚨 Connection Error: {e}")
        return None

@st.cache_data
def run_query(query):
    """Runs a SQL query and returns a Pandas DataFrame."""
    client = get_client()
    if client:
        return client.query(query).to_dataframe()
    return pd.DataFrame()

# --- 3. DATA INGESTION ---
with st.spinner('Fetching live data from BigQuery...'):
    
    # KPI Query: Top-level metrics
    # Revenue = Sum of payments. Orders = Count of unique order_ids.
    sql_kpi = f"""
        SELECT 
            (SELECT COUNT(DISTINCT order_id) FROM `{PROJECT_ID}.{DATASET}.fct_orders`) as total_orders,
            (SELECT SUM(payment_value) FROM `{PROJECT_ID}.{DATASET}.dim_payments`) as total_revenue,
            (SELECT AVG(review_score) FROM `{PROJECT_ID}.{DATASET}.dim_reviews`) as avg_csat,
            (SELECT COUNT(DISTINCT customer_unique_id) FROM `{PROJECT_ID}.{DATASET}.dim_customers`) as unique_customers
    """
    df_kpi = run_query(sql_kpi)

    # Insight 1: Monthly Sales Trend
    # Joining Orders (for Date) + Order Items (for Price)
    sql_trend = f"""
        SELECT 
            DATE_TRUNC(DATE(o.purchase_at), MONTH) as month,
            SUM(i.price) as revenue
        FROM `{PROJECT_ID}.{DATASET}.fct_orders` o
        JOIN `{PROJECT_ID}.{DATASET}.fct_order_items` i ON o.order_id = i.order_id
        WHERE o.order_status = 'delivered'
        GROUP BY 1 ORDER BY 1
    """
    df_trend = run_query(sql_trend)

    # Insight 2: Top Categories by Sales
    sql_cat = f"""
        SELECT 
            p.category_name, 
            SUM(i.price) as revenue
        FROM `{PROJECT_ID}.{DATASET}.fct_order_items` i
        JOIN `{PROJECT_ID}.{DATASET}.dim_products` p ON i.product_id = p.product_id
        WHERE p.category_name IS NOT NULL
        GROUP BY 1 ORDER BY 2 DESC LIMIT 10
    """
    df_cat = run_query(sql_cat)

    # Insight 3: Delivery Speed vs. Customer Satisfaction (Critical Insight)
    # Joining Reviews + Orders to see if slow delivery = bad review
    sql_qual = f"""
        SELECT 
            r.review_score,
            AVG(o.time_to_delivery_hours) / 24 as avg_days_to_deliver
        FROM `{PROJECT_ID}.{DATASET}.dim_reviews` r
        JOIN `{PROJECT_ID}.{DATASET}.fct_orders` o ON r.order_id = o.order_id
        WHERE o.order_status = 'delivered' 
          AND o.time_to_delivery_hours IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """
    df_qual = run_query(sql_qual)

    # Insight 4: Payment Methods Preference
    sql_pay = f"""
        SELECT payment_type, COUNT(*) as count 
        FROM `{PROJECT_ID}.{DATASET}.dim_payments` 
        GROUP BY 1 ORDER BY 2 DESC
    """
    df_pay = run_query(sql_pay)

    # Insight 5: Geographic Revenue Distribution
    # dim_customers connects to fct_orders via 'customer_id'
    sql_geo = f"""
        SELECT 
            c.state,
            SUM(i.price) as revenue
        FROM `{PROJECT_ID}.{DATASET}.fct_order_items` i
        JOIN `{PROJECT_ID}.{DATASET}.fct_orders` o ON i.order_id = o.order_id
        JOIN `{PROJECT_ID}.{DATASET}.dim_customers` c ON o.customer_id = c.customer_id
        GROUP BY 1 ORDER BY 2 DESC LIMIT 10
    """
    df_geo = run_query(sql_geo)


# --- 4. VISUALIZATION LAYOUT ---

# Top Row: Executive KPIs
if not df_kpi.empty:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Revenue", f"R$ {df_kpi['total_revenue'][0]:,.0f}")
    col2.metric("Total Orders", f"{df_kpi['total_orders'][0]:,.0f}")
    col3.metric("CSAT Score", f"{df_kpi['avg_csat'][0]:.2f} / 5.0")
    col4.metric("Active Customers", f"{df_kpi['unique_customers'][0]:,.0f}")
    st.divider()

# Tabbed Analysis
tab1, tab2, tab3 = st.tabs(["📈 Sales Performance", "🚚 Operations & Quality", "💰 Financials"])

# TAB 1: SALES
with tab1:
    st.subheader("Revenue Trends & Product Mix")
    
    # Split layout: Trend (Line) and Categories (Bar)
    c1, c2 = st.columns([2, 1])
    
    with c1:
        st.markdown("**Monthly Revenue Growth**")
        if not df_trend.empty:
            fig, ax = plt.subplots(figsize=(10, 5))
            sns.lineplot(data=df_trend, x='month', y='revenue', marker='o', color='teal', ax=ax)
            ax.set_ylabel("Revenue (BRL)")
            plt.xticks(rotation=45)
            st.pyplot(fig)
            
    with c2:
        st.markdown("**Top 10 Categories**")
        if not df_cat.empty:
            st.dataframe(
                df_cat.style.format({"revenue": "R$ {:,.0f}"}), 
                hide_index=True, 
                use_container_width=True
            )

# TAB 2: OPERATIONS
with tab2:
    st.subheader("Does Delivery Speed Impact Customer Happiness?")
    
    q1, q2 = st.columns([2, 1])
    with q1:
        if not df_qual.empty:
            fig, ax = plt.subplots(figsize=(10, 5))
            sns.barplot(data=df_qual, x='review_score', y='avg_days_to_deliver', palette='RdYlGn', ax=ax)
            ax.set_xlabel("Review Score (Stars)")
            ax.set_ylabel("Avg Delivery Time (Days)")
            st.pyplot(fig)
    
    with q2:
        st.info("""
        **Operational Insight:**
        There is a direct correlation between speed and satisfaction. 
        Orders rated **1 Star** typically took significantly longer to arrive than **5 Star** orders.
        """)

    st.divider()
    
    st.subheader("Geographic Hotspots")
    if not df_geo.empty:
        fig, ax = plt.subplots(figsize=(10, 4))
        sns.barplot(data=df_geo, x='state', y='revenue', palette='Blues_d', ax=ax)
        ax.set_title("Top 10 States by Revenue")
        st.pyplot(fig)

# TAB 3: FINANCIALS
with tab3:
    st.subheader("Payment Profile")
    
    if not df_pay.empty:
        f1, f2 = st.columns([1, 2])
        with f1:
            st.dataframe(df_pay, hide_index=True, use_container_width=True)
        
        with f2:
            fig, ax = plt.subplots(figsize=(6, 6))
            ax.pie(df_pay['count'], labels=df_pay['payment_type'], autopct='%1.1f%%', colors=sns.color_palette('pastel'))
            ax.set_title("Payment Method Distribution")
            st.pyplot(fig)