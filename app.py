import os
import time
import uuid

import requests
import streamlit as st

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
if "://" not in API_BASE:
    API_BASE = f"https://{API_BASE}"
API_URL = f"{API_BASE}/api/request"
STATUS_URL = f"{API_BASE}/api/status"
CONFIG_URL = f"{API_BASE}/api/config"
RESET_URL = f"{API_BASE}/api/reset"
BENCHMARK_URL = f"{API_BASE}/api/benchmark"

st.set_page_config(
    page_title="Multi-Strategy Rate Limiter",
    page_icon="⚡",
    layout="centered",
)

st.title("Multi-Strategy Rate Limiter")
st.caption("A rate limiter gateway dashboard for exploring strategies and performance.")

if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())[:8]
user_id = st.session_state.user_id

with st.sidebar:
    st.header("⚙️ Gateway Configuration")
    strategy = st.selectbox(
        "Strategy",
        ("sliding_window", "token_bucket", "fixed_window"),
    )
    capacity = st.slider("Capacity", min_value=1, max_value=30, value=5)
    window_seconds = st.slider(
        "Window seconds",
        min_value=1,
        max_value=60,
        value=10,
    )
    st.caption(f"Session ID: {user_id}")

    if st.button("Apply Config"):
        try:
            response = requests.post(
                CONFIG_URL,
                json={
                    "capacity": capacity,
                    "window_seconds": window_seconds,
                    "strategy": strategy,
                },
                timeout=5,
            )
            response.raise_for_status()
            st.success("Configuration applied.")
        except requests.exceptions.ConnectionError:
            st.error("Backend is offline. Start it with `uvicorn main:app --reload`.")

    if st.button("Reset All Limits"):
        try:
            response = requests.post(RESET_URL, timeout=5)
            response.raise_for_status()
            st.success("All rate limits reset.")
        except requests.exceptions.ConnectionError:
            st.error("Backend is offline. Start it with `uvicorn main:app --reload`.")

col1, col2 = st.columns(2)
with col1:
    user_tier = st.selectbox("User Tier", ("free", "pro", "enterprise"))
with col2:
    endpoint = st.selectbox(
        "Target Endpoint",
        ("/api/standard", "/api/heavy-computation"),
    )


def fire_request():
    headers = {"x-user-tier": user_tier}
    params = {"user_id": user_id, "endpoint": endpoint}
    try:
        response = requests.post(
            API_URL,
            headers=headers,
            params=params,
            timeout=5,
        )
        if response.status_code == 200:
            st.toast("✅ Request successful!")
        elif response.status_code == 429:
            st.toast("🔴 Too Many Requests (Rate Limit Exceeded)")
        else:
            response.raise_for_status()
            st.toast(f"Request completed with status {response.status_code}.")
    except requests.exceptions.ConnectionError:
        st.error("Backend is offline. Start it with `uvicorn main:app --reload`.")


request_col, burst_col = st.columns(2)
with request_col:
    if st.button("📤 Send Single Request"):
        fire_request()
with burst_col:
    if st.button("💥 Burst Test (10 requests)"):
        for request_index in range(10):
            fire_request()
            if request_index < 9:
                time.sleep(0.02)

st.subheader("Live Status")
try:
    status_response = requests.get(
        STATUS_URL,
        params={"user_id": user_id, "endpoint": endpoint},
        headers={"x-user-tier": user_tier},
        timeout=5,
    )
    status_response.raise_for_status()
    status_data = status_response.json()

    active_strategy = str(status_data.get("strategy", strategy))
    strategy_name = active_strategy.replace("_", " ").title()
    st.subheader(f"{strategy_name} Status")

    current_usage = status_data.get(
        "current_usage",
        status_data.get("current_count", status_data.get("current_requests")),
    )
    if current_usage is None:
        requests_data = status_data.get("requests", [])
        current_usage = (
            len(requests_data)
            if isinstance(requests_data, (list, tuple, set, dict))
            else requests_data
        )
    capacity_value = status_data.get("capacity", capacity)
    window_value = status_data.get(
        "window_seconds",
        status_data.get("window_span", window_seconds),
    )

    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Current Usage", current_usage)
    metric_col2.metric("Capacity", capacity_value)
    metric_col3.metric("Window Span (seconds)", window_value)
    st.info(status_data.get("details", "No engine-specific details available."))
except requests.exceptions.RequestException:
    st.warning("Unable to reach the backend for live status.")

st.subheader("Performance Lab")
st.caption("This tests the currently active backend module.")
num_requests = st.slider(
    "Request count",
    min_value=1000,
    max_value=10000,
    step=1000,
    value=1000,
)

if st.button("🚀 Run Active Module Test"):
    try:
        with st.spinner("Running benchmark..."):
            benchmark_response = requests.post(
                BENCHMARK_URL,
                params={"num_requests": num_requests},
                timeout=30,
            )
            benchmark_response.raise_for_status()
            benchmark_data = benchmark_response.json()

        mode = str(benchmark_data["mode"])
        execution_time_ms = benchmark_data["execution_time_ms"]
        st.metric(mode, f"{execution_time_ms} ms")
        if "DSA" in mode and "Non-DSA" not in mode:
            st.success("Great work: the O(1) deque keeps requests fast.")
        else:
            st.warning("The O(N) list-scan slows down as the request count grows.")
    except requests.exceptions.ConnectionError:
        st.error("Backend is offline. Start it with `uvicorn main:app --reload`.")
