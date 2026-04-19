"""
app.py - Cruise Pricing Intelligence
Citi Leisure & Gaming Equity Research
Prototype - RCL · NCLH · CCL · VIK
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
from datetime import timedelta
import os
import requests
import json

st.set_page_config(
    page_title="Cruise Pricing Intelligence",
    page_icon="🚢",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
* { font-family: 'Inter', sans-serif; }
.stApp { background: #0f1117; color: #e0e0e0; }
h1,h2,h3,h4,h5,h6 { color: #ffffff !important; }
[data-testid="stSidebar"] {
    background: #1a1d27;
    border-right: 1px solid #2d3148;
}
[data-testid="stSidebar"] * { color: #ffffff !important; }
[data-testid="stSidebar"] p { color: #8b92a9 !important; }
[data-testid="stMetric"] {
    background: #1e2235;
    border: 1px solid #2d3148;
    border-radius: 12px;
    padding: 20px;
}
[data-testid="stMetricLabel"] {
    color: #8b92a9 !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
}
[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-size: 30px !important;
    font-weight: 700 !important;
}
.stTabs [data-baseweb="tab-list"] {
    background: #1a1d27;
    border-radius: 10px;
    padding: 4px;
    border: 1px solid #2d3148;
}
.stTabs [data-baseweb="tab"] {
    color: #8b92a9 !important;
    border-radius: 8px;
    font-weight: 500;
    font-size: 13px;
    padding: 8px 20px;
}
.stTabs [aria-selected="true"] {
    background: #2d3148 !important;
    color: #ffffff !important;
}
.chat-msg-user {
    background: #2d3148;
    border-radius: 12px 12px 4px 12px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #e0e0e0;
    font-size: 14px;
}
.chat-msg-ai {
    background: #1e2235;
    border: 1px solid #2d3148;
    border-radius: 12px 12px 12px 4px;
    padding: 12px 16px;
    margin: 8px 0;
    color: #e0e0e0;
    font-size: 14px;
    line-height: 1.7;
}
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

C = {
    "RCL":"#60a5fa","NCLH":"#f87171",
    "CCL":"#fbbf24","VIK":"#34d399",
    "green":"#22c55e","red":"#ef4444",
    "card":"#1e2235","border":"#2d3148",
    "text":"#e0e0e0","muted":"#8b92a9"
}

CHART = dict(
    paper_bgcolor="#0f1117",
    plot_bgcolor="#1e2235",
    font=dict(family="Inter",color="#e0e0e0",size=12),
    margin=dict(l=50,r=30,t=50,b=40)
)

AX = dict(
    xaxis=dict(gridcolor="#2d3148",linecolor="#2d3148"),
    yaxis=dict(gridcolor="#2d3148",linecolor="#2d3148")
)

LH = dict(bgcolor="#1e2235",bordercolor="#2d3148",
          borderwidth=1,orientation="h",y=1.02,x=0)
LV = dict(bgcolor="#1e2235",bordercolor="#2d3148",borderwidth=1)

# ── DATA ─────────────────────────────────────────────────────
@st.cache_data(ttl=30)
def load():
    path = os.path.join("data","cruise_prices.csv")
    if not os.path.exists(path):
        st.error("Run: python3 scraper.py first.")
        st.stop()
    df = pd.read_csv(path)
    df["scrape_date"]     = pd.to_datetime(df["scrape_date"])
    df["pppn"]            = pd.to_numeric(df["pppn"],           errors="coerce")
    df["discount_pct"]    = pd.to_numeric(df["discount_pct"],   errors="coerce").fillna(0)
    df["duration_nights"] = pd.to_numeric(df["duration_nights"],errors="coerce")
    return df

df_all = load()

# ── SIDEBAR ──────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:20px 0;'>
        <div style='font-size:36px;'>🚢</div>
        <div style='font-size:15px;font-weight:700;color:#fff;margin-top:8px;'>
            Cruise Pricing Intel
        </div>
        <div style='font-size:10px;color:#8b92a9;letter-spacing:1.5px;margin-top:4px;'>
            CITI LEISURE & GAMING RESEARCH
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    operators = st.multiselect(
        "OPERATOR",["RCL","NCLH","CCL","VIK"],
        default=["RCL","NCLH","CCL","VIK"]
    )
    dests  = ["All"] + sorted(df_all["destination"].dropna().unique().tolist())
    dest   = st.selectbox("DESTINATION", dests)
    cabins = ["All"] + sorted(df_all["cabin_category"].dropna().unique().tolist())
    cabin  = st.selectbox("CABIN CATEGORY", cabins)
    period = st.radio("TIME PERIOD",["1 Week","2 Weeks","1 Month"],index=2)

    st.divider()
    latest = df_all["scrape_date"].max()
    st.markdown(f"""
    <div style='font-size:11px;color:#8b92a9;line-height:2;'>
        <div>📅 Data through {latest.strftime("%b %d, %Y")}</div>
        <div>📊 {len(df_all):,} records</div>
        <div>🏢 4 operators tracked</div>
        <div>📍 5 regions covered</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh Data", use_container_width=True, type="primary"):
        st.cache_data.clear()
        st.rerun()

# ── FILTER ───────────────────────────────────────────────────
df = df_all[df_all["operator"].isin(operators)].copy()
if dest  != "All": df = df[df["destination"]   == dest]
if cabin != "All": df = df[df["cabin_category"] == cabin]

today    = df["scrape_date"].max()
days_map = {"1 Week":7,"2 Weeks":14,"1 Month":30}
n_days   = days_map[period]
cutoff   = today - timedelta(days=n_days)
df_p     = df[df["scrape_date"] >= cutoff]

# Period-aware comparison points
period_ago  = today - timedelta(days=n_days)
period_2ago = today - timedelta(days=n_days*2)
week_ago    = today - timedelta(days=7)
mon_ago     = today - timedelta(days=30)

# ── HEADER ───────────────────────────────────────────────────
st.markdown(f"""
<div style='padding:8px 0 20px 0;'>
    <div style='font-size:26px;font-weight:700;color:#ffffff;'>
        🚢 Cruise Pricing Intelligence
    </div>
    <div style='font-size:13px;color:#8b92a9;margin-top:4px;'>
        Citi Leisure & Gaming Research &nbsp;·&nbsp;
        RCL · NCLH · CCL · VIK &nbsp;·&nbsp;
        {latest.strftime("%B %d, %Y")} &nbsp;·&nbsp;
        <span style='color:#60a5fa;font-weight:600;'>{period} view</span>
    </div>
</div>
<hr style='border:none;border-top:1px solid #2d3148;margin-bottom:24px;'>
""", unsafe_allow_html=True)

# ── KPI CARDS — PERIOD AWARE ──────────────────────────────────
cols = st.columns(4)
kpi_data = {}
for col, op, inv in [
    (cols[0],"RCL","normal"),(cols[1],"NCLH","inverse"),
    (cols[2],"CCL","normal"),(cols[3],"VIK","normal")
]:
    if op not in operators:
        continue
    od      = df[df["operator"]==op]
    # Today's PPPN
    tod     = od[od["scrape_date"]==today]["pppn"].mean()
    # Compare vs start of selected period
    prev    = od[od["scrape_date"]==period_ago]["pppn"].mean()
    # If no exact date match, use average of that day range
    if np.isnan(prev):
        prev = od[
            (od["scrape_date"] >= period_ago - timedelta(days=2)) &
            (od["scrape_date"] <= period_ago + timedelta(days=2))
        ]["pppn"].mean()

    chg = ((tod-prev)/prev*100) if (prev and not np.isnan(prev) and not np.isnan(tod)) else 0
    kpi_data[op] = {"pppn": tod, "chg": chg}

    col.metric(
        label=op,
        value=f"${tod:.0f}" if not np.isnan(tod) else "N/A",
        delta=f"{chg:+.1f}% vs {period} ago",
        delta_color=inv
    )

st.markdown("<br>", unsafe_allow_html=True)

# ── BUILD DATA SUMMARY FOR AI ─────────────────────────────────
def build_data_summary():
    lines = [f"Cruise pricing data as of {today.strftime('%B %d, %Y')}. Period: {period}."]
    lines.append(f"Total records: {len(df_all):,}")
    lines.append("")
    lines.append("PPPN (Price Per Person Per Night) by operator:")
    for op in ["RCL","NCLH","CCL","VIK"]:
        od  = df_all[df_all["operator"]==op]
        avg = od["pppn"].mean()
        disc = (od["discount_pct"]>0).mean()*100
        avg_disc = od[od["discount_pct"]>0]["discount_pct"].mean()
        lines.append(f"  {op}: avg PPPN ${avg:.0f}, {disc:.1f}% sailings discounted, avg discount {avg_disc:.1f}%")
    lines.append("")
    lines.append("RCL vs NCLH gap by destination:")
    rcl_d  = df_all[df_all["operator"]=="RCL"].groupby("destination")["pppn"].mean()
    nclh_d = df_all[df_all["operator"]=="NCLH"].groupby("destination")["pppn"].mean()
    gap_df = pd.DataFrame({"RCL":rcl_d,"NCLH":nclh_d}).dropna()
    gap_df["Gap"] = gap_df["RCL"] - gap_df["NCLH"]
    for dest_name, row in gap_df.iterrows():
        lines.append(f"  {dest_name}: RCL ${row['RCL']:.0f} vs NCLH ${row['NCLH']:.0f} — gap ${row['Gap']:.0f}")
    lines.append("")
    lines.append("KPI cards right now:")
    for op, d in kpi_data.items():
        lines.append(f"  {op}: ${d['pppn']:.0f} PPPN, {d['chg']:+.1f}% vs {period} ago")
    lines.append("")
    lines.append("Context: RCL earnings April 30 2026, NCLH earnings May 6 2026.")
    lines.append("Iran conflict started Feb 28 2026, Hormuz blockade, ceasefire April 7-9, peace talks failed April 18.")
    lines.append("US CPI March 2026: +3.3% YoY. Michigan consumer sentiment: 47.6 all-time record low.")
    lines.append("NCLH CEO replaced by John Chidsey under Elliott Management pressure Feb 2026.")
    lines.append("RCL net leverage < 3x. NCLH net leverage 5.3x.")
    return "\n".join(lines)

# ── TABS ─────────────────────────────────────────────────────
t1,t2,t3,t4,t5,t6 = st.tabs([
    "📈  PPPN Trends",
    "📊  Price Tracker",
    "⚖️   Comparables",
    "📉  Discount Depth",
    "📋  Earnings Brief",
    "🤖  AI Analyst"
])

# ════════════════════════════════════════════════════════════
# TAB 1 — PPPN TRENDS
# ════════════════════════════════════════════════════════════
with t1:
    st.markdown("<h3 style='color:#ffffff;'>30-Day PPPN Trend by Operator</h3>",
                unsafe_allow_html=True)
    st.caption("Price Per Person Per Night — core yield metric. Diverging lines confirm RCL strength vs NCLH pressure.")

    trend = df_p.groupby(["scrape_date","operator"])["pppn"].mean().reset_index()
    fig = go.Figure()
    for op in ["RCL","NCLH","CCL","VIK"]:
        if op not in operators: continue
        d = trend[trend["operator"]==op].sort_values("scrape_date").copy()
        if d.empty: continue
        fig.add_trace(go.Scatter(
            x=d["scrape_date"], y=d["pppn"], mode="lines",
            line=dict(color=C[op],width=1,dash="dot"),
            opacity=0.2, showlegend=False,
            hovertemplate=f"<b>{op}</b><br>%{{x|%b %d}}<br>$%{{y:.0f}}<extra></extra>"
        ))
        d["roll"] = d["pppn"].rolling(7,min_periods=1).mean()
        fig.add_trace(go.Scatter(
            x=d["scrape_date"], y=d["roll"], mode="lines", name=op,
            line=dict(color=C[op],width=3),
            hovertemplate=f"<b>{op} 7d avg</b><br>%{{x|%b %d}}<br>$%{{y:.0f}}<extra></extra>"
        ))
    for label, dt, clr in [
        ("RCL Earnings Apr 30","2026-04-30","#818cf8"),
        ("NCLH Earnings May 6","2026-05-06","#a78bfa")
    ]:
        fig.add_shape(type="line",x0=dt,x1=dt,y0=0,y1=1,
                      xref="x",yref="paper",
                      line=dict(color=clr,width=1.5,dash="dash"))
        fig.add_annotation(x=dt,y=0.98,xref="x",yref="paper",
                           text=label,showarrow=False,
                           font=dict(color="#c4b5fd",size=10),
                           xanchor="left",yanchor="top")
    fig.update_layout(**CHART,**AX,height=420,
                      xaxis_title="Date",yaxis_title="Avg PPPN ($)",
                      hovermode="x unified",legend=LH)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("<h3 style='color:#ffffff;'>PPPN Heatmap — Operator vs Destination</h3>",
                unsafe_allow_html=True)
    st.caption("Darker = higher pricing power.")
    pivot = df_p.groupby(["operator","destination"])["pppn"].mean().unstack(fill_value=0).round(0)
    if not pivot.empty:
        fig2 = go.Figure(go.Heatmap(
            z=pivot.values, x=pivot.columns.tolist(), y=pivot.index.tolist(),
            colorscale=[[0,"#1e2235"],[0.35,"#1e3a5c"],[0.7,"#1d4ed8"],[1,"#60a5fa"]],
            text=[[f"${v:.0f}" for v in r] for r in pivot.values],
            texttemplate="%{text}", textfont=dict(size=14,color="white"),
            hovertemplate="<b>%{y}</b><br>%{x}<br>$%{z:.0f} PPPN<extra></extra>",
            showscale=True
        ))
        fig2.update_layout(**CHART,**AX,height=280)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("<h3 style='color:#ffffff;'>PPPN by Cabin Category</h3>",
                unsafe_allow_html=True)
    st.caption("Suite premium reveals demand at the high end of each operator.")
    cab_data = df_p.groupby(["operator","cabin_category"])["pppn"].mean().reset_index()
    fig3 = px.bar(
        cab_data, x="cabin_category", y="pppn",
        color="operator", barmode="group", color_discrete_map=C,
        category_orders={"cabin_category":["Interior","Oceanview","Balcony","Suite"]},
        labels={"cabin_category":"Cabin","pppn":"Avg PPPN ($)","operator":"Operator"}
    )
    fig3.update_layout(**CHART,**AX,height=360,legend=LV)
    st.plotly_chart(fig3, use_container_width=True)

# ════════════════════════════════════════════════════════════
# TAB 2 — PRICE TRACKER
# ════════════════════════════════════════════════════════════
with t2:
    st.markdown("<h3 style='color:#ffffff;'>Price Change Summary</h3>",
                unsafe_allow_html=True)
    st.caption("🟢 ▲ = rising &nbsp;&nbsp; 🔴 ▼ = falling")

    # Use period-aware comparison
    t_now  = df[df["scrape_date"]==today].groupby(
        ["operator","destination"])["pppn"].mean().reset_index()
    t_now.columns = ["Operator","Destination","Now"]

    t_prev = df[df["scrape_date"]>=period_ago].groupby(
        ["operator","destination"])["pppn"].mean().reset_index()
    t_prev.columns = ["Operator","Destination","PrevPeriod"]

    t_mon = df[df["scrape_date"]>=mon_ago].groupby(
        ["operator","destination"])["pppn"].mean().reset_index()
    t_mon.columns = ["Operator","Destination","MonthAvg"]

    tbl = t_now.merge(t_prev,on=["Operator","Destination"],how="left") \
               .merge(t_mon, on=["Operator","Destination"],how="left")

    tbl["Period%"] = ((tbl["Now"]-tbl["PrevPeriod"])/tbl["PrevPeriod"]*100).round(1)
    tbl["MoM%"]    = ((tbl["Now"]-tbl["MonthAvg"]) /tbl["MonthAvg"]*100).round(1)

    def fmt(v):
        if pd.isna(v): return "—"
        return f"🟢 ▲ {abs(v):.1f}%" if v>0 else f"🔴 ▼ {abs(v):.1f}%"

    def sig(row):
        m = today.month
        if m in [1,2,3]:                       return "🌊 Wave Season"
        if row["Period%"] > 3:                 return "📈 Yield Strengthening"
        if row["Period%"] < -3:                return "📉 Yield Weakening"
        if m==4 and row["Operator"]=="RCL":    return "📋 Pre-Earnings RCL Apr 30"
        if m==5 and row["Operator"]=="NCLH":   return "📋 Pre-Earnings NCLH May 6"
        if m in [2,3,4]:                       return "⚠️ Geopolitical Watch"
        return "📊 Stable"

    tbl["PPPN"]   = tbl["Now"].apply(lambda x: f"${x:.0f}" if pd.notna(x) else "N/A")
    tbl["Change"] = tbl["Period%"].apply(fmt)
    tbl["MoM"]    = tbl["MoM%"].apply(fmt)
    tbl["Signal"] = tbl.apply(sig,axis=1)

    st.dataframe(
        tbl[["Operator","Destination","PPPN","Change","MoM","Signal"]]
          .sort_values(["Operator","Destination"]),
        use_container_width=True, hide_index=True, height=460,
        column_config={
            "Operator":    st.column_config.TextColumn("Operator",    width="small"),
            "Destination": st.column_config.TextColumn("Destination", width="medium"),
            "PPPN":        st.column_config.TextColumn("PPPN Today",  width="small"),
            "Change":      st.column_config.TextColumn(f"{period} Change", width="medium"),
            "MoM":         st.column_config.TextColumn("Month-over-Month", width="medium"),
            "Signal":      st.column_config.TextColumn("Signal",      width="large"),
        }
    )

    st.markdown("<h3 style='color:#ffffff;'>Market Signals</h3>",
                unsafe_allow_html=True)
    s1,s2 = st.columns(2)
    with s1:
        rcl_w  = tbl[tbl["Operator"]=="RCL"]["Period%"].mean()
        nclh_w = tbl[tbl["Operator"]=="NCLH"]["Period%"].mean()
        if pd.notna(rcl_w) and pd.notna(nclh_w):
            if rcl_w > nclh_w:
                st.success(
                    f"✅ **RCL vs NCLH Gap Widening**\n\n"
                    f"RCL {period}: {rcl_w:+.1f}%  |  NCLH: {nclh_w:+.1f}%\n\n"
                    f"Long RCL / Short NCLH thesis supported"
                )
            else:
                st.warning(
                    f"⚠️ **Yield Gap Narrowing — Monitor**\n\n"
                    f"RCL: {rcl_w:+.1f}%  |  NCLH: {nclh_w:+.1f}%"
                )
    with s2:
        nd = df_all[df_all["operator"]=="NCLH"]["discount_pct"].mean()
        rd = df_all[df_all["operator"]=="RCL"]["discount_pct"].mean()
        st.error(
            f"📉 **Discount Depth Signal**\n\n"
            f"NCLH avg discount: {nd:.1f}%\n\n"
            f"RCL avg discount: {rd:.1f}%\n\n"
            f"NCLH discounting {(nd/max(rd,0.1)):.1f}x more than RCL"
        )

# ════════════════════════════════════════════════════════════
# TAB 3 — COMPARABLES
# ════════════════════════════════════════════════════════════
with t3:
    st.markdown("<h3 style='color:#ffffff;'>Comparable Sailing Matcher</h3>",
                unsafe_allow_html=True)
    st.caption("Same destination · Similar duration · Same cabin. 🏆 = cheapest operator.")

    def dur_bucket(n):
        if n<=4: return "Short (2-4n)"
        if n<=7: return "Week (5-7n)"
        if n<=10: return "Extended (8-10n)"
        return "Long (11+n)"

    recent = df[df["scrape_date"]>=today-timedelta(days=7)].copy()
    recent["dur"] = recent["duration_nights"].apply(dur_bucket)
    comp = recent.groupby(
        ["destination","dur","cabin_category","operator"]
    )["pppn"].mean().reset_index()
    piv = comp.pivot_table(
        index=["destination","dur","cabin_category"],
        columns="operator", values="pppn"
    ).reset_index()
    piv.columns.name = None
    for op in ["RCL","NCLH","CCL","VIK"]:
        if op not in piv.columns: piv[op] = np.nan
    ops_av = [o for o in ["RCL","NCLH","CCL","VIK"] if o in piv.columns]
    piv["Best"]   = piv[ops_av].min(axis=1)
    piv["High"]   = piv[ops_av].max(axis=1)
    piv["BestOp"] = piv[ops_av].idxmin(axis=1)
    piv["Gap%"]   = ((piv["High"]-piv["Best"])/piv["Best"]*100).round(1)
    piv["NOps"]   = piv[ops_av].notna().sum(axis=1)
    piv = piv[piv["NOps"]>=2].sort_values("Gap%",ascending=False)

    cc = st.columns(3)
    for i,(_,row) in enumerate(piv.head(12).iterrows()):
        c  = cc[i%3]
        gc = "#ef4444" if row["Gap%"]>20 else "#f59e0b" if row["Gap%"]>10 else "#22c55e"
        items = ""
        for op in ["RCL","NCLH","CCL","VIK"]:
            if op in row and pd.notna(row[op]):
                best = row.get("BestOp")==op
                high = abs(row[op]-row["High"])<0.5
                clr  = "#22c55e" if best else "#f87171" if high else "#e0e0e0"
                wt   = "700" if best else "400"
                bdg  = " 🏆" if best else ""
                items += (
                    f"<div style='display:flex;justify-content:space-between;"
                    f"padding:5px 0;color:{clr};font-weight:{wt};"
                    f"border-bottom:1px solid #2d3148;'>"
                    f"<span>{op}{bdg}</span><span>${row[op]:.0f}/nt</span></div>"
                )
        c.markdown(f"""
        <div style='background:#1e2235;border:1px solid #2d3148;
                    border-radius:10px;padding:14px;margin-bottom:10px;'>
            <div style='font-size:10px;color:#8b92a9;text-transform:uppercase;margin-bottom:10px;'>
                {row['destination']} · {row['dur']} · {row['cabin_category']}
            </div>
            {items}
            <div style='display:flex;justify-content:space-between;align-items:center;margin-top:10px;'>
                <span style='font-size:11px;color:#8b92a9;'>Price Gap</span>
                <span style='font-size:18px;font-weight:700;color:{gc};'>{row['Gap%']:.1f}%</span>
            </div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<h3 style='color:#ffffff;'>RCL vs NCLH PPPN Gap by Destination</h3>",
                unsafe_allow_html=True)
    st.caption("Green = RCL commands higher price. Wider = stronger yield divergence thesis.")
    rcl_d  = recent[recent["operator"]=="RCL"].groupby("destination")["pppn"].mean()
    nclh_d = recent[recent["operator"]=="NCLH"].groupby("destination")["pppn"].mean()
    gap_df = pd.DataFrame({"RCL":rcl_d,"NCLH":nclh_d}).dropna()
    gap_df["Gap"] = gap_df["RCL"] - gap_df["NCLH"]
    gap_df = gap_df.reset_index().sort_values("Gap",ascending=True)
    fg = go.Figure(go.Bar(
        y=gap_df["destination"], x=gap_df["Gap"], orientation="h",
        marker_color=[C["green"] if v>0 else C["red"] for v in gap_df["Gap"]],
        text=[f"${v:.0f}" for v in gap_df["Gap"]],
        textposition="outside", textfont=dict(color="#e0e0e0"),
        hovertemplate="<b>%{y}</b><br>RCL premium: $%{x:.0f}/nt<extra></extra>"
    ))
    fg.update_layout(**CHART,**AX,height=320,
                     xaxis_title="RCL PPPN minus NCLH PPPN ($)",yaxis_title="")
    st.plotly_chart(fg, use_container_width=True)

# ════════════════════════════════════════════════════════════
# TAB 4 — DISCOUNT DEPTH
# ════════════════════════════════════════════════════════════
with t4:
    st.markdown("<h3 style='color:#ffffff;'>Promotional Intensity by Operator</h3>",
                unsafe_allow_html=True)
    st.caption("% sailings discounted. Higher = more inventory pressure = yield risk.")

    d1,d2 = st.columns(2)
    with d1:
        promo = df_all.groupby("operator").apply(
            lambda x: (x["discount_pct"]>0).mean()*100
        ).reset_index()
        promo.columns = ["Operator","Intensity"]
        promo = promo[promo["Operator"].isin(operators)].sort_values("Intensity")
        fp = go.Figure(go.Bar(
            y=promo["Operator"], x=promo["Intensity"], orientation="h",
            marker_color=[C.get(o,"#888") for o in promo["Operator"]],
            text=[f"{v:.1f}%" for v in promo["Intensity"]],
            textposition="outside", textfont=dict(color="#e0e0e0",size=13),
            hovertemplate="<b>%{y}</b><br>%{x:.1f}% discounted<extra></extra>"
        ))
        fp.update_layout(
            **CHART, height=300,
            title=dict(text="% Sailings with Discount",font=dict(color="#ffffff")),
            xaxis=dict(range=[0,40],gridcolor="#2d3148",linecolor="#2d3148"),
            yaxis=dict(gridcolor="#2d3148",linecolor="#2d3148"),
            xaxis_title="% sailings", yaxis_title=""
        )
        st.plotly_chart(fp, use_container_width=True)

    with d2:
        depth = df_all[df_all["discount_pct"]>0].groupby(
            "operator")["discount_pct"].mean().reset_index()
        depth.columns = ["Operator","AvgDisc"]
        depth = depth[depth["Operator"].isin(operators)].sort_values("AvgDisc")
        fd = go.Figure(go.Bar(
            y=depth["Operator"], x=depth["AvgDisc"], orientation="h",
            marker_color=[C.get(o,"#888") for o in depth["Operator"]],
            text=[f"{v:.1f}%" for v in depth["AvgDisc"]],
            textposition="outside", textfont=dict(color="#e0e0e0",size=13),
            hovertemplate="<b>%{y}</b><br>Avg %{x:.1f}% off<extra></extra>"
        ))
        fd.update_layout(
            **CHART,**AX, height=300,
            title=dict(text="Average Discount Depth",font=dict(color="#ffffff")),
            xaxis_title="avg % off", yaxis_title=""
        )
        st.plotly_chart(fd, use_container_width=True)

    st.markdown("<h3 style='color:#ffffff;'>Promotional Intensity Trend — 30 Days</h3>",
                unsafe_allow_html=True)
    st.caption("Rising line = more discounting = yield pressure building.")
    dt = df_all.groupby(["scrape_date","operator"]).apply(
        lambda x: (x["discount_pct"]>0).mean()*100
    ).reset_index()
    dt.columns = ["Date","Operator","Intensity"]
    fdt = go.Figure()
    for op in ["RCL","NCLH","CCL","VIK"]:
        if op not in operators: continue
        d = dt[dt["Operator"]==op].sort_values("Date")
        if d.empty: continue
        fdt.add_trace(go.Scatter(
            x=d["Date"], y=d["Intensity"], mode="lines+markers", name=op,
            line=dict(color=C[op],width=2.5), marker=dict(size=5),
            hovertemplate=f"<b>{op}</b><br>%{{x|%b %d}}<br>%{{y:.1f}}%<extra></extra>"
        ))
    fdt.update_layout(**CHART,**AX,height=360,
                      xaxis_title="Date",yaxis_title="% sailings discounted",
                      hovermode="x unified",legend=LH)
    st.plotly_chart(fdt, use_container_width=True)

# ════════════════════════════════════════════════════════════
# TAB 5 — EARNINGS BRIEF
# ════════════════════════════════════════════════════════════
with t5:
    st.markdown("<h3 style='color:#ffffff;'>Pre-Earnings Pricing Brief</h3>",
                unsafe_allow_html=True)
    st.caption("Automated synthesis from 30 days of PPPN data with suggested earnings call questions.")

    EARNINGS_QS = {
        "RCL": [
            "Management guided net yield growth of +2.1% to +4.1% for 2026. Our pricing data shows PPPN tracking at ${pppn:.0f}. Can you confirm whether booking pace for Q2 and Q3 2026 is running ahead or behind yield guidance?",
            "Caribbean PPPN is showing {period_chg:+.1f}% over the past {period}. How are you thinking about pricing power in Caribbean versus newer destinations like Icon's private island?",
            "Promotional intensity on RCL sailings is at {disc:.1f}% of sailings discounted — below peers. Is this reflective of strong demand or are you seeing any close-in booking softness heading into Q3?",
            "With the Iran ceasefire breaking down and oil back above $100, what is the net yield impact of elevated fuel on your 2026 guidance, and how much are you hedged?",
        ],
        "NCLH": [
            "NCLH PPPN is tracking at ${pppn:.0f} versus RCL at a meaningfully higher level on comparable routes. Management has spoken about geographic rebalancing. Can you quantify the yield impact of current itinerary mix?",
            "Our pricing data shows {disc:.1f}% of NCLH sailings with active discounts — higher than peers. Is this intentional close-in inventory management or is demand softer than expected?",
            "Elliott Management installed John Chidsey as CEO in February. What is the new team's specific plan to close the yield gap with Royal Caribbean and on what timeline do you expect results?",
            "Regent Seven Seas represents your ultra-premium exposure. How is Regent pricing holding versus Viking Ocean, and is there an opportunity to accelerate capacity at the luxury tier?",
        ],
        "CCL": [
            "Carnival brand PPPN is at ${pppn:.0f}. With Michigan consumer sentiment at record lows and real wages negative, how is Carnival holding occupancy without sacrificing yield?",
            "Holland America PPPN appears elevated versus Carnival brand in our data. Is this structural — a shift in customer demographic — or simply itinerary mix reflecting higher Alaska and Europe exposure?",
            "Princess has significant Alaska exposure. With fuel costs elevated due to the Iran situation, what is the net yield impact if oil stays above $100 through summer?",
            "Can you update us on the debt reduction timeline? Net leverage remains higher than Royal Caribbean peers and investors want a clear path to below 4x EBITDA.",
        ],
        "VIK": [
            "Viking PPPN is tracking at ${pppn:.0f} — significantly above all public peers. What does this pricing premium tell us about the resilience of the ultra-premium consumer in the current macro environment?",
            "Viking's promotional intensity appears at {disc:.1f}% of sailings discounted — nearly zero. Is this pricing discipline reflective of genuine demand strength or deliberate supply constraint?",
            "How does Viking river pricing compare to Viking ocean on comparable European itineraries, and which segment is growing faster in terms of new bookings for 2027?",
            "If Viking were to IPO, what comparable public company multiple would be most appropriate given PPPN premium and demographic profile versus Regent, Silversea, and Lindblad?",
        ]
    }

    e1,e2,e3,e4 = st.tabs([
        "🔵  RCL — Apr 30",
        "🔴  NCLH — May 6",
        "🟡  CCL — Jun 2026",
        "🟢  VIK — Private"
    ])

    for etab, ticker, accent, rdate in [
        (e1,"RCL","#60a5fa","April 30, 2026"),
        (e2,"NCLH","#f87171","May 6, 2026"),
        (e3,"CCL","#fbbf24","June 2026"),
        (e4,"VIK","#34d399","Private — No Public Earnings")
    ]:
        with etab:
            od = df_all[df_all["operator"]==ticker].copy()
            if od.empty:
                st.info(f"No data for {ticker}")
                continue

            td = od["scrape_date"].max()
            wa = td - timedelta(days=7)
            ma = td - timedelta(days=30)
            m2 = td - timedelta(days=60)

            pt = od[od["scrape_date"]==td]["pppn"].mean()
            pw = od[od["scrape_date"]>=wa]["pppn"].mean()
            pm = od[od["scrape_date"]>=ma]["pppn"].mean()

            # Fix 0.0% MoM — use first available vs last 7 days
            first_week = od[od["scrape_date"] <= od["scrape_date"].min() + timedelta(days=7)]["pppn"].mean()
            last_week  = od[od["scrape_date"] >= td - timedelta(days=7)]["pppn"].mean()

            mom = ((last_week - first_week) / first_week * 100) \
                  if (first_week and not np.isnan(first_week)) else 0
            wow = ((pw - pm) / pm * 100) \
                  if (pm and not np.isnan(pm) and not np.isnan(pw)) else 0

            pn  = (od[od["scrape_date"]>=wa]["discount_pct"]>0).mean()*100
            pp  = (od[od["scrape_date"]>=ma]["discount_pct"]>0).mean()*100
            dd  = od[(od["discount_pct"]>0)&(od["scrape_date"]>=wa)]["discount_pct"].mean()
            if np.isnan(dd): dd = 0

            wc = C["green"] if wow>0 else C["red"]
            mc = C["green"] if mom>0 else C["red"]

            period_chg = kpi_data.get(ticker, {}).get("chg", 0)

            st.markdown(f"""
            <div style='background:#1e2235;border:1px solid {accent}44;
                        border-radius:12px;padding:24px;margin:12px 0;'>
                <div style='font-size:11px;font-weight:600;color:{accent};
                            text-transform:uppercase;letter-spacing:1px;margin-bottom:18px;'>
                    📊 Yield Snapshot · {rdate}
                </div>
                <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:24px;'>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;text-transform:uppercase;margin-bottom:6px;'>PPPN Today</div>
                        <div style='font-size:32px;font-weight:700;color:#fff;'>${pt:.0f}</div>
                    </div>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;text-transform:uppercase;margin-bottom:6px;'>Week-over-Week</div>
                        <div style='font-size:32px;font-weight:700;color:{wc};'>
                            {"▲" if wow>0 else "▼"} {abs(wow):.1f}%
                        </div>
                    </div>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;text-transform:uppercase;margin-bottom:6px;'>30-Day Trend</div>
                        <div style='font-size:32px;font-weight:700;color:{mc};'>
                            {"▲" if mom>0 else "▼"} {abs(mom):.1f}%
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            sig_txt = ("⚠️ Discounting Increasing — Yield Risk" if pn>pp+5
                       else "✅ Pricing Discipline Holding" if pn<=pp
                       else "📊 Stable Promotional Activity")
            sig_clr = (C["red"] if pn>pp+5 else C["green"] if pn<=pp else "#f59e0b")

            st.markdown(f"""
            <div style='background:#1e2235;border:1px solid #2d3148;
                        border-radius:12px;padding:24px;margin:12px 0;'>
                <div style='font-size:11px;font-weight:600;color:#8b92a9;
                            text-transform:uppercase;letter-spacing:1px;margin-bottom:18px;'>
                    📉 Promotional Activity
                </div>
                <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:24px;margin-bottom:16px;'>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;margin-bottom:6px;'>Intensity Now</div>
                        <div style='font-size:28px;font-weight:700;color:#fff;'>{pn:.1f}%</div>
                    </div>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;margin-bottom:6px;'>Prior Period</div>
                        <div style='font-size:28px;font-weight:700;color:#fff;'>{pp:.1f}%</div>
                    </div>
                    <div>
                        <div style='font-size:11px;color:#8b92a9;margin-bottom:6px;'>Avg Disc Depth</div>
                        <div style='font-size:28px;font-weight:700;color:#fff;'>{dd:.1f}%</div>
                    </div>
                </div>
                <div style='font-size:14px;font-weight:600;color:{sig_clr};'>{sig_txt}</div>
            </div>
            """, unsafe_allow_html=True)

            yd  = "positive" if mom>0 else "under pressure"
            dw  = "increasing" if pn>pp+3 else "easing" if pn<pp else "stable"
            summary = (f"{ticker} PPPN 30-day trend {mom:+.1f}% — "
                       f"yield trend {yd}, promotional intensity {pn:.1f}% and {dw}. "
                       f"Current avg PPPN ${pt:.0f}. Report: {rdate}.")

            st.markdown(f"""
            <div style='background:linear-gradient(135deg,#0d2d1a,#1a1d27);
                        border:1px solid #22c55e44;border-radius:12px;
                        padding:24px;margin:12px 0;'>
                <div style='font-size:11px;color:#86efac;text-transform:uppercase;
                            letter-spacing:1px;margin-bottom:12px;font-weight:600;'>
                    ✍️ Analyst Summary
                </div>
                <div style='font-size:15px;color:#fff;font-weight:500;line-height:1.8;'>
                    {summary}
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown(f"""
            <div style='background:#1e2235;border:1px solid {accent}33;
                        border-radius:12px;padding:24px;margin:12px 0;'>
                <div style='font-size:11px;font-weight:600;color:{accent};
                            text-transform:uppercase;letter-spacing:1px;margin-bottom:18px;'>
                    🎯 Suggested Earnings Call Questions
                </div>
            """, unsafe_allow_html=True)

            for i, q in enumerate(EARNINGS_QS.get(ticker,[])):
                q_fmt = q.format(
                    pppn=pt, wow=wow, mom=mom,
                    disc=pn, period=period,
                    period_chg=period_chg
                )
                st.markdown(f"""
                <div style='margin-bottom:14px;padding:14px;
                            background:#252a3d;border-radius:8px;
                            border-left:3px solid {accent};'>
                    <div style='font-size:11px;color:{accent};font-weight:600;margin-bottom:6px;'>Q{i+1}</div>
                    <div style='font-size:14px;color:#e0e0e0;line-height:1.7;'>{q_fmt}</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════
# TAB 6 — AI ANALYST
# ════════════════════════════════════════════════════════════
with t6:
    st.markdown("<h3 style='color:#ffffff;'>🤖 AI Analyst</h3>",
                unsafe_allow_html=True)
    st.caption(
        "Ask questions about the pricing data, operators, or earnings. "
        "The AI has full access to the dashboard data and market context."
    )

    # Initialize chat history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Display chat history
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f"""
            <div class='chat-msg-user'>
                <strong style='color:#60a5fa;'>You</strong><br>{msg['content']}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class='chat-msg-ai'>
                <strong style='color:#34d399;'>AI Analyst</strong><br>{msg['content']}
            </div>
            """, unsafe_allow_html=True)

    # Suggested questions
    if not st.session_state.chat_history:
        st.markdown("""
        <div style='margin:16px 0 8px 0;'>
            <div style='font-size:12px;color:#8b92a9;font-weight:600;
                        text-transform:uppercase;letter-spacing:0.5px;margin-bottom:12px;'>
                Suggested questions
            </div>
        </div>
        """, unsafe_allow_html=True)
        suggested = [
            "Which operator has the strongest yield momentum right now?",
            "Why is NCLH discounting more than RCL?",
            "What should I watch for on RCL's earnings call April 30?",
            "Is the RCL vs NCLH trade still valid based on this data?",
            "How is the Iran conflict affecting cruise pricing?",
        ]
        q_cols = st.columns(2)
        for i, q in enumerate(suggested):
            if q_cols[i%2].button(q, key=f"sq_{i}", use_container_width=True):
                st.session_state.chat_history.append({"role":"user","content":q})
                st.rerun()

    # Input box
    user_input = st.chat_input("Ask about cruise pricing, operators, or earnings...")

    if user_input:
        st.session_state.chat_history.append(
            {"role":"user","content":user_input}
        )

        # Build context and call API
        data_summary = build_data_summary()

        system_prompt = f"""You are an expert equity research analyst at Citi covering 
Leisure & Gaming under James Hardiman. You specialize in cruise line equities — 
Royal Caribbean (RCL), Norwegian Cruise Line Holdings (NCLH), Carnival Corporation (CCL), 
and Viking (VIK, private).

You have access to real-time cruise pricing intelligence data:

{data_summary}

Answer questions concisely and analytically. Reference specific PPPN numbers, 
discount percentages, and market signals from the data. Frame answers as a 
sell-side analyst would — with a clear view, supporting data points, and risks.
Use dollar signs and percentages. Be direct. Maximum 3-4 paragraphs per answer."""

        messages = []
        for msg in st.session_state.chat_history[:-1]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role":"user","content":user_input})

        with st.spinner("Analyzing..."):
            try:
                api_key = os.environ.get("ANTHROPIC_API_KEY", "")
                response = requests.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01"
                    },
                    json={
                        "model": "claude-haiku-4-5-20251001",
                        "max_tokens": 1000,
                        "system": system_prompt,
                        "messages": messages
                    }
                )
                data = response.json()
                if "content" in data:
                    answer = data["content"][0]["text"]
                elif "error" in data:
                    answer = f"API error: {data['error']['message']}"
                else:
                    answer = f"Unexpected response. Check API key."
            except Exception as e:
                answer = f"API error: {e}. Check your connection."

        st.session_state.chat_history.append(
            {"role":"assistant","content":answer}
        )
        st.rerun()

    # Clear button
    if st.session_state.chat_history:
        if st.button("🗑️ Clear conversation", type="secondary"):
            st.session_state.chat_history = []
            st.rerun()