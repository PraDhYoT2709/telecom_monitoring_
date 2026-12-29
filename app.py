"""Run with: python -m streamlit run app.py"""
import time
import pandas as pd
import plotly.express as px
import streamlit as st
from ran_monitor import store
from ran_monitor.analysis import analyze
from ran_monitor.rules import KPIS

st.set_page_config(page_title="RAN Monitor", page_icon="📡", layout="wide")
st.markdown("""<style>
.block-container{max-width:1380px;padding-top:2rem}
[data-testid="stMetric"]{background:white;border:1px solid #dce6ef;border-radius:12px;padding:15px}
[data-testid="stMetricLabel"]{color:#52687a}
</style>""", unsafe_allow_html=True)

with st.spinner("Preparing 30 days of simulated cellular telemetry…"):
    store.initialize()
st.sidebar.title("📡 RAN Monitor")
st.sidebar.caption("Synthetic cellular network · LTE-like KPIs")
live = st.sidebar.toggle("Auto-advance simulation", value=False,
                         help="Adds one simulated hour every 10 seconds while the dashboard is active.")
if st.sidebar.button("Advance one hour", use_container_width=True):
    store.advance()
    st.session_state["last_tick"] = time.monotonic()
st.sidebar.caption("Offline means an expected sample was not received; it does not prove a physical tower outage.")
st.sidebar.divider()
st.sidebar.markdown("**Data source**  \n50 simulated sites · hourly KPI samples")
st.sidebar.caption("No live network connection. Demo thresholds are not operator standards.")

@st.fragment(run_every=10 if live else None)
def dashboard():
    now = time.monotonic()
    last = st.session_state.get("last_tick", now)
    if live and now-last >= 9.5:
        store.advance()
        last = now
    st.session_state["last_tick"] = last
    times = store.stamps()
    st.title("Network operations overview")
    st.caption("Monitor radio performance, identify suspected faults and inspect each cell's KPI history.")
    top = st.columns([2, 1])
    with top[0]:
        selected = st.selectbox("Snapshot (simulated time)", ["Latest","Historical"] , key="mode")
        ts = times[0] if selected == "Latest" else st.selectbox("Reporting hour", times)
    with top[1]:
        region = st.selectbox("Region", ["All regions","North","East","South","West","Central"])
    sites, alerts = analyze(store.snapshot(ts))
    if region != "All regions":
        sites = sites[sites.region == region]
        alerts = alerts[alerts.region == region]
    st.caption(f"Reporting hour: {ts} · {len(sites)} expected sites")
    counts = sites.status.value_counts()
    cols = st.columns(5)
    for col,label,value in zip(cols,["Sites monitored","Healthy","Degraded","Offline","Health score"],
                                 [len(sites),int(counts.get("Healthy",0)),
                                  int(counts.get("Warning",0)+counts.get("Critical",0)),
                                  int(counts.get("Offline",0)),
                                  f"{sites.health_score.mean():.0f}/100"]):
        col.metric(label,value)
    overview,detail,report = st.tabs(["Network overview","Cell explorer","Alert report"])
    with overview:
        left,right = st.columns([1,1])
        with left:
            st.subheader("Site health")
            status = sites.status.value_counts().rename_axis("Status").reset_index(name="Sites")
            fig = px.bar(status,x="Status",y="Sites",color="Status",text_auto=True,
                         color_discrete_map={"Healthy":"#15976b","Warning":"#d89b19",
                                             "Critical":"#e05252","Offline":"#64748b"})
            fig.update_layout(showlegend=False, height=300, margin=dict(l=0,r=0,t=10,b=0))
            st.plotly_chart(fig,use_container_width=True)
        with right:
            st.subheader("Suspected faults")
            if alerts.empty:
                st.success("No detected faults at this reporting hour.")
            else:
                fc = alerts.fault.value_counts().rename_axis("Fault").reset_index(name="Alerts")
                fig = px.bar(fc,x="Alerts",y="Fault",orientation="h",text_auto=True,
                             color_discrete_sequence=["#0284c7"])
                fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),
                                  yaxis={"categoryorder":"total ascending"})
                st.plotly_chart(fig,use_container_width=True)
        st.subheader("Cell status")
        filter_status = st.multiselect("Filter status",["Healthy","Warning","Critical","Offline"],
                                       default=["Healthy","Warning","Critical","Offline"])
        view = sites[sites.status.isin(filter_status)]
        st.dataframe(view[["site_id","region","status","health_score","suspected_faults"]],
                     hide_index=True,use_container_width=True)
        st.download_button("Export snapshot CSV", sites.to_csv(index=False).encode(), "site_snapshot.csv","text/csv")
    with detail:
        cell = st.selectbox("Cell site",sites.site_id.tolist())
        duration = st.selectbox("Historical window",[24,72,168,720],index=1,format_func=lambda h:f"{h} hours")
        current = sites[sites.site_id==cell].iloc[0]
        st.markdown(f"**{cell} · {current['status']} · {current['region']}**")
        if current["status"] == "Offline":
            st.warning("No KPI sample was received for the selected hour.")
        for start in (0,4):
            keys = list(KPIS)[start:start+4]
            for col,k in zip(st.columns(len(keys)),keys):
                name,unit = KPIS[k]
                col.metric(name, "—" if pd.isna(current[k]) else f"{current[k]:.1f} {unit}")
        trend = store.history(cell, ts, duration)
        k = st.selectbox("KPI to plot", list(KPIS), format_func=lambda x:KPIS[x][0])
        title,unit = KPIS[k]
        fig = px.line(trend,x="ts",y=k,labels={"ts":"Reporting hour",k:f"{title} ({unit})"})
        fig.update_traces(connectgaps=False,line_color="#0284c7")
        fig.update_layout(height=350,margin=dict(l=0,r=0,t=10,b=0))
        st.plotly_chart(fig,use_container_width=True)
        st.caption("Gaps indicate missing telemetry; missing samples are not converted to zeros.")
        cell_alerts = alerts[alerts.site_id==cell]
        for a in cell_alerts.to_dict("records"):
            st.warning(f"{a['severity']} · {a['fault']} — {a['evidence']}. {a['recommended_action']}")
        if cell_alerts.empty:
            st.success("No detected faults for this cell.")
    with report:
        st.subheader("Alert register")
        severity = st.multiselect("Severity",["Warning","Critical"],default=["Warning","Critical"])
        filtered = alerts[alerts.severity.isin(severity)]
        st.dataframe(filtered,hide_index=True,use_container_width=True)
        st.download_button("Export alerts CSV",filtered.to_csv(index=False).encode(),"network_alerts.csv","text/csv")
        st.info("Root causes are hypotheses inferred from KPIs, not verified physical faults. Health score is a simple rule-based indicator.")
dashboard()
