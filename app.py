
import streamlit as st
import os
import json
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from google import genai

from railway_api import (
    live_status,
    train_schedule,
    between_stations
)

# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(
    page_title="Railway AI Assistant",
    page_icon="🚆",
    layout="wide"
)

# ==========================================
# CSS DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #f1f5f9;
    color: #0f172a;
}

h1, h2, h3 {
    color: #1e3a8a !important;
}

[data-testid="stMetric"] {
    background-color: #ffffff;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #dbeafe;
}

[data-testid="stMetricValue"],
[data-testid="stMetricLabel"] {
    color: #0f172a;
}

.stButton > button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    width: 100%;
    font-weight: bold;
}

.stButton > button:hover {
    background-color: #1d4ed8;
    color: white;
}

[data-testid="stSidebar"] {
    background-color: #e0e7ff;
}

.coach {
    display: inline-block;
    min-width: 48px;
    padding: 12px 6px;
    margin: 5px;
    border-radius: 7px;
    text-align: center;
    color: white;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# HEADER
# ==========================================

st.title("🚆 Live Railway AI Assistant")

st.caption(
    "Smart railway information powered by RailRadar "
    "and Google Gemini AI"
)

# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("🚉 Railway Services")

mode = st.sidebar.radio(
    "Select Service",
    [
        "Live Train Status",
        "Train Schedule",
        "Trains Between Stations"
    ]
)

st.sidebar.divider()

st.sidebar.subheader("Station Codes")

st.sidebar.markdown("""
- **SBC** — KSR Bengaluru
- **MAS** — Chennai Central
- **NDLS** — New Delhi
- **SC** — Secunderabad
- **BZA** — Vijayawada
- **MYS** — Mysuru
- **YPR** — Yesvantpur
""")

st.sidebar.divider()

st.sidebar.info(
    "Railway data is retrieved from RailRadar. "
    "Verify important journey details on NTES."
)

# ==========================================
# SESSION STATE
# ==========================================

if "railway_result" not in st.session_state:
    st.session_state.railway_result = None

if "previous_mode" not in st.session_state:
    st.session_state.previous_mode = mode

if "ai_answer" not in st.session_state:
    st.session_state.ai_answer = None

if st.session_state.previous_mode != mode:

    st.session_state.railway_result = None
    st.session_state.ai_answer = None
    st.session_state.previous_mode = mode

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def format_duration(minutes):

    try:
        minutes = int(minutes)

        return (
            f"{minutes // 60}h "
            f"{minutes % 60}m"
        )

    except (ValueError, TypeError):
        return "Unavailable"


def fetch_result(function, *args):

    st.session_state.railway_result = None
    st.session_state.ai_answer = None

    try:

        with st.spinner("Fetching railway information..."):

            st.session_state.railway_result = function(*args)

    except Exception as e:

        st.error(f"Railway API request failed: {e}")


def get_gemini_key():

    key = os.getenv("GEMINI_API_KEY")

    if not key:

        try:
            key = st.secrets["GEMINI_API_KEY"]

        except Exception:
            key = None

    return key


def flatten_fields(data, prefix=""):

    rows = []

    if isinstance(data, dict):

        for key, value in data.items():

            label = f"{prefix} {key}".strip()

            if isinstance(value, dict):

                rows.extend(
                    flatten_fields(value, label)
                )

            elif isinstance(value, list):

                if all(
                    not isinstance(v, (dict, list))
                    for v in value
                ):

                    rows.append({
                        "Information": label,
                        "Value": ", ".join(map(str, value))
                    })

            elif value is not None:

                rows.append({
                    "Information": label,
                    "Value": str(value)
                })

    return rows


# ==========================================
# LIVE TRAIN STATUS INPUT
# ==========================================

if mode == "Live Train Status":

    st.header("📍 Live Train Running Status")

    number = st.text_input(
        "Enter Train Number",
        "12627"
    )

    if st.button("🔍 Get / Refresh Live Status"):

        if number.strip().isdigit():

            fetch_result(
                live_status,
                number.strip()
            )

        else:

            st.warning("Enter a valid train number.")

# ==========================================
# TRAIN SCHEDULE INPUT
# ==========================================

elif mode == "Train Schedule":

    st.header("📅 Train Schedule")

    number = st.text_input(
        "Enter Train Number",
        "12627"
    )

    if st.button("🔍 Get Train Schedule"):

        if number.strip().isdigit():

            fetch_result(
                train_schedule,
                number.strip()
            )

        else:

            st.warning("Enter a valid train number.")

# ==========================================
# BETWEEN STATIONS INPUT
# ==========================================

else:

    st.header("🚉 Find Trains Between Stations")

    col1, col2 = st.columns(2)

    with col1:

        source = st.text_input(
            "Source Station Code",
            "SBC"
        )

    with col2:

        destination = st.text_input(
            "Destination Station Code",
            "MAS"
        )

    if st.button("🔍 Search Trains"):

        source = source.upper().strip()
        destination = destination.upper().strip()

        if not source or not destination:

            st.warning("Enter both station codes.")

        elif source == destination:

            st.warning(
                "Source and destination must be different."
            )

        else:

            fetch_result(
                between_stations,
                source,
                destination
            )

# ==========================================
# DISPLAY API RESULTS
# ==========================================

result = st.session_state.railway_result

if result is not None:

    if not isinstance(result, dict):

        st.error("Unexpected railway API response.")

    elif result.get("success") is False:

        st.error("Railway provider returned an error.")

        message = result.get("message")

        if isinstance(message, str):
            st.warning(message)

    else:

        data = result.get("data", {})

        if not isinstance(data, dict):
            data = {}

        st.divider()

        timestamp = result.get(
            "meta", {}
        ).get("timestamp")

        if timestamp:

            st.caption(
                f"API response time: {timestamp}"
            )

        # ==================================
        # BETWEEN STATIONS DASHBOARD
        # ==================================

        if mode == "Trains Between Stations":

            trains = data.get("trains", [])

            if not trains:

                st.warning("No matching trains found.")

            else:

                st.success(
                    f"{len(trains)} train records found"
                )

                start_name = data.get(
                    "from", {}
                ).get("name", "Source")

                end_name = data.get(
                    "to", {}
                ).get("name", "Destination")

                st.header(
                    f"{start_name} → {end_name}"
                )

                fastest = min(
                    trains,
                    key=lambda x: x.get(
                        "duration", float("inf")
                    )
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Total Trains",
                    len(trains)
                )

                c2.metric(
                    "Fastest Journey",
                    format_duration(
                        fastest.get("duration")
                    )
                )

                c3.metric(
                    "Fastest Train",
                    fastest["train"]["number"]
                )

                # ---------------- FILTERS ----------------

                c1, c2 = st.columns(2)

                with c1:

                    sort_by = st.selectbox(
                        "Sort Trains",
                        [
                            "Departure Time",
                            "Shortest Duration",
                            "Fewest Stops"
                        ]
                    )

                with c2:

                    train_types = sorted({
                        item["train"].get(
                            "type", "Other"
                        )
                        for item in trains
                    })

                    selected_type = st.selectbox(
                        "Filter Train Type",
                        ["All"] + train_types
                    )

                selected_day = st.selectbox(
                    "Filter Scheduled Running Day",
                    [
                        "All Days",
                        "Monday",
                        "Tuesday",
                        "Wednesday",
                        "Thursday",
                        "Friday",
                        "Saturday",
                        "Sunday"
                    ]
                )

                filtered = list(trains)

                if selected_type != "All":

                    filtered = [
                        item for item in filtered
                        if item["train"].get("type")
                        == selected_type
                    ]

                if selected_day != "All Days":

                    day_code = selected_day[:3].lower()

                    filtered = [
                        item for item in filtered
                        if day_code in item["train"].get(
                            "runDays", []
                        )
                    ]

                if sort_by == "Shortest Duration":

                    filtered.sort(
                        key=lambda x: x.get(
                            "duration", float("inf")
                        )
                    )

                elif sort_by == "Fewest Stops":

                    filtered.sort(
                        key=lambda x: x.get(
                            "totalHaltsBetween",
                            float("inf")
                        )
                    )

                else:

                    filtered.sort(
                        key=lambda x: x["from"].get(
                            "departure", ""
                        )
                    )

                st.caption(
                    f"Showing {len(filtered)} train records"
                )

                if not filtered:
                    st.info("No trains match these filters.")

                # ---------------- TRAIN CARDS ----------------

                for item in filtered:

                    train = item["train"]
                    start = item["from"]
                    end = item["to"]

                    with st.container(border=True):

                        st.subheader(
                            f"🚆 {train['name']}"
                        )

                        st.caption(
                            f"Train No: {train['number']} | "
                            f"{train.get('type', '')}"
                        )

                        c1, c2, c3 = st.columns(3)

                        c1.metric(
                            "Departure",
                            start.get("departure", "-")
                        )

                        c2.metric(
                            "Journey Duration",
                            format_duration(
                                item.get("duration")
                            )
                        )

                        c3.metric(
                            "Arrival",
                            end.get("arrival", "-")
                        )

                        c1, c2 = st.columns(2)

                        c1.write(
                            f"📍 {start.get('name', '')}"
                        )

                        c2.write(
                            f"📍 {end.get('name', '')}"
                        )

                        st.write(
                            f"**Distance:** "
                            f"{item.get('distance', '-')} km"
                            f" | **Stops:** "
                            f"{item.get('totalHaltsBetween', '-')}"
                        )

                        st.write(
                            "**Running Days:** " +
                            ", ".join(
                                train.get("runDays", [])
                            ).title()
                        )

                        if end.get("day", 1) > start.get("day", 1):

                            st.info(
                                "🌙 Arrival on a later day"
                            )

                # ---------------- CHART ----------------

                if filtered:

                    st.subheader(
                        "📊 Journey Duration Comparison"
                    )

                    chart_data = pd.DataFrame([
                        {
                            "Train": item["train"]["number"],
                            "Duration (minutes)": item.get(
                                "duration"
                            )
                        }
                        for item in filtered
                    ])

                    st.bar_chart(
                        chart_data.set_index("Train")
                    )

                st.caption(
                    "These are scheduled services, "
                    "not confirmed seat availability "
                    "or live running times."
                )

        # ==================================
        # TRAIN SCHEDULE DASHBOARD
        # ==================================

        elif mode == "Train Schedule":

            train = data.get("train", {})
            route = data.get("route", [])

            if not train:

                st.warning(
                    "Train information is unavailable."
                )

            else:

                st.header(
                    f"🚆 {train.get('name', 'Train')}"
                )

                st.caption(
                    f"Train Number: "
                    f"{train.get('number', 'N/A')} | "
                    f"{train.get('type', 'N/A')}"
                )

                source = train.get("source", {})
                destination = train.get("destination", {})

                # ---------------- MAIN JOURNEY ----------------

                with st.container(border=True):

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Source",
                        source.get("code", "N/A")
                    )

                    c1.write(
                        source.get("name", "")
                    )

                    c2.metric(
                        "Journey Duration",
                        format_duration(
                            train.get("duration")
                        )
                    )

                    c3.metric(
                        "Destination",
                        destination.get("code", "N/A")
                    )

                    c3.write(
                        destination.get("name", "")
                    )

                # ---------------- TRAIN METRICS ----------------

                c1, c2, c3, c4 = st.columns(4)

                c1.metric(
                    "Distance",
                    f"{train.get('distance', 'N/A')} km"
                )

                c2.metric(
                    "Total Halts",
                    train.get("totalHalts", "N/A")
                )

                c3.metric(
                    "Average Speed",
                    f"{train.get('avgSpeed', 'N/A')} km/h"
                )

                c4.metric(
                    "Maximum Speed",
                    f"{train.get('maxSpeed', 'N/A')} km/h"
                )

                st.write(
                    "**Return Train:**",
                    train.get("returnTrain", "N/A")
                )

                # ---------------- RUNNING DAYS ----------------

                st.subheader("📅 Running Days")

                days = [
                    "mon", "tue", "wed", "thu",
                    "fri", "sat", "sun"
                ]

                running_days = train.get("runDays", [])

                cols = st.columns(7)

                for col, day in zip(cols, days):

                    with col:

                        if day in running_days:

                            st.success(day.upper())

                        else:

                            st.error(day.upper())

                # ---------------- TRAVEL CLASSES ----------------

                st.subheader("💺 Travel Classes")

                class_names = {
                    "1A": "First AC",
                    "2A": "Second AC",
                    "3A": "Third AC",
                    "3E": "AC Economy",
                    "SL": "Sleeper",
                    "CC": "AC Chair Car",
                    "EC": "Executive Chair Car",
                    "2S": "Second Sitting"
                }

                classes = train.get("classes", [])

                if classes:

                    cols = st.columns(
                        min(len(classes), 4)
                    )

                    for i, item in enumerate(classes):

                        with cols[i % len(cols)]:

                            with st.container(border=True):

                                st.subheader(item)

                                st.write(
                                    class_names.get(
                                        item, item
                                    )
                                )

                else:

                    st.info("Travel classes unavailable.")

                st.caption(
                    "Listed classes do not indicate "
                    "confirmed seat availability."
                )

                # ---------------- COACH POSITION ----------------

                st.subheader("🚃 Coach Position")

                coach_position = train.get(
                    "coachPosition", ""
                )

                if coach_position:

                    import html

                    coaches = coach_position.split("-")

                    coach_html = ""

                    for coach in coaches:

                        if coach == "ENG":

                            color = "#dc2626"

                        elif coach.startswith("B"):

                            color = "#2563eb"

                        elif coach.startswith("A"):

                            color = "#7c3aed"

                        elif coach.startswith("S"):

                            color = "#0d9488"

                        else:

                            color = "#64748b"

                        safe_coach = html.escape(coach)

                        coach_html += (
                            f'<span class="coach" '
                            f'style="background:{color};">'
                            f'{safe_coach}</span>'
                        )

                    st.markdown(
                        coach_html,
                        unsafe_allow_html=True
                    )

                else:

                    st.info("Coach position unavailable.")

                # ---------------- STATION ROUTE ----------------

                st.subheader("📍 Station-wise Route")

                rows = []

                for item in route:

                    if not isinstance(item, dict):
                        continue

                    station = item.get("station", {})

                    if not isinstance(station, dict):
                        station = {}

                    code = station.get(
                        "code",
                        item.get("stationCode", item.get("code"))
                    )

                    name = station.get(
                        "name",
                        item.get("stationName", item.get("name"))
                    )

                    if not code and not name:
                        continue

                    rows.append({
                        "Station Code": code or "-",
                        "Station Name": name or "-",
                        "Arrival": item.get("arrival") or "-",
                        "Departure": item.get("departure") or "-",
                        "Day": item.get("day", "-"),
                        "Distance (km)": item.get("distance", "-")
                    })

                if rows:

                    route_df = pd.DataFrame(rows)

                    search_station = st.text_input(
                        "Search Station"
                    )

                    if search_station:

                        mask = (
                            route_df["Station Name"]
                            .astype(str)
                            .str.contains(
                                search_station,
                                case=False,
                                regex=False
                            )
                            |
                            route_df["Station Code"]
                            .astype(str)
                            .str.contains(
                                search_station,
                                case=False,
                                regex=False
                            )
                        )

                        route_df = route_df[mask]

                    st.dataframe(
                        route_df,
                        use_container_width=True,
                        hide_index=True
                    )

                else:

                    st.info(
                        "Station-wise route fields are "
                        "unavailable or require mapping."
                    )

                st.link_button(
                    "🎫 Book Tickets on IRCTC",
                    "https://www.irctc.co.in/"
                )

        # ==================================
        # LIVE RUNNING STATUS DASHBOARD
        # ==================================

        elif mode == "Live Train Status":

            st.header("📍 Live Running Information")

            train = data.get("train", {})

            if not isinstance(train, dict):
                train = {}

            train_name = train.get(
                "name",
                data.get("trainName", "Train Status")
            )

            st.subheader(f"🚆 {train_name}")

            # Display provider fields without raw JSON

            rows = flatten_fields(data)

            if rows:

                st.dataframe(
                    pd.DataFrame(rows),
                    hide_index=True,
                    use_container_width=True
                )

            else:

                st.info(
                    "Live running information is "
                    "currently unavailable."
                )

            st.caption(
                "Use Get / Refresh Live Status to "
                "request updated information."
            )

            st.warning(
                "Live data may be delayed. "
                "Verify important details on NTES."
            )

        # ==================================
        # GEMINI AI ASSISTANT
        # ==================================

        st.divider()

        st.header("🤖 AI Railway Assistant")

        st.caption(
            "Ask questions about the retrieved train data."
        )

        question = st.text_input(
            "Ask your question",
            placeholder="Which train is the fastest?"
        )

        if st.button("✨ Ask AI"):

            if not question.strip():

                st.warning("Please enter a question.")

            else:

                st.session_state.ai_answer = None

                try:

                    api_key = get_gemini_key()

                    if not api_key:

                        raise ValueError(
                            "Gemini API key is missing"
                        )

                    client = genai.Client(
                        api_key=api_key
                    )

                    prompt = f"""
                    You are an Indian Railway AI Assistant.

                    Selected service:
                    {mode}

                    Railway API information:
                    {json.dumps(result)}

                    User question:
                    {question}

                    Instructions:

                    1. Answer using only the railway data.
                    2. Never invent train timings.
                    3. Never invent delays or locations.
                    4. Explain clearly and concisely.
                    5. Use tables or bullet points when useful.
                    6. Say unavailable if information is missing.
                    7. Distinguish scheduled and live timings.
                    8. Do not claim confirmed seat availability.
                    """

                    with st.spinner(
                        "AI is analysing railway information..."
                    ):

                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=prompt
                        )

                    st.session_state.ai_answer = response.text

                except Exception as e:

                    st.error(
                        f"AI request failed: {e}"
                    )

        if st.session_state.ai_answer:

            with st.container(border=True):

                st.markdown("### ✨ AI Response")

                st.markdown(
                    st.session_state.ai_answer
                )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    "[Official Indian Railways NTES]"
    "(https://enquiry.indianrail.gov.in/ntes/)"
    " | "
    "[IRCTC Ticket Booking]"
    "(https://www.irctc.co.in/)"
)

st.caption(
    "Railway AI Assistant | Python + Streamlit + "
    "RailRadar API + Gemini AI"
)
