
import streamlit as st
import cv2
import pandas as pd
import plotly.express as px
import time

from datetime import datetime
from ultralytics import YOLO
from db_config import get_connection


# PAGE SETTINGS
st.set_page_config(
    page_title="AI Classroom Analytics",
    page_icon="🎓",
    layout="wide"
)

CLASS_NAME = "CSE-A"
CAPACITY = 60
SAVE_INTERVAL_SECONDS = 10


# LOAD YOLO MODEL
@st.cache_resource
def load_model():
    return YOLO("yolo11n.pt")


model = load_model()


# SESSION STATE
if "camera_running" not in st.session_state:
    st.session_state.camera_running = False

if "camera" not in st.session_state:
    st.session_state.camera = None

if "last_saved_time" not in st.session_state:
    st.session_state.last_saved_time = time.time()


# SAVE RECORD TO MYSQL
def save_record(total):

    conn = None
    cursor = None

    try:
        conn = get_connection()

        if conn is None:
            raise Exception("Database connection failed")

        male = int(total * 0.6)
        female = total - male

        now = datetime.now()
        occupancy = round(total / CAPACITY * 100, 2)

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO classroom_records
            (
                class_name,
                record_date,
                record_time,
                student_count,
                male_count,
                female_count,
                classroom_capacity,
                occupancy_percentage
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            CLASS_NAME,
            now.date(),
            now.strftime("%H:%M:%S"),
            total,
            male,
            female,
            CAPACITY,
            occupancy
        ))

        conn.commit()

        return True, f"Record saved! People Count: {total}"

    except Exception as e:
        if conn:
            conn.rollback()

        return False, f"Save Error: {e}"

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


# GET RECENT RECORDS
def get_records():

    conn = get_connection()

    if conn is None:
        return pd.DataFrame()

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM classroom_records
            ORDER BY record_id DESC
            LIMIT 100
        """)

        rows = cursor.fetchall()
        cursor.close()

        return pd.DataFrame(rows)

    finally:
        conn.close()


# GET DASHBOARD STATS
def get_stats():

    conn = get_connection()

    if conn is None:
        return {}

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                COUNT(*) AS total_records,
                COALESCE(SUM(student_count), 0) AS total_people,
                COALESCE(AVG(student_count), 0) AS avg_people,
                COALESCE(MAX(student_count), 0) AS max_people
            FROM classroom_records
        """)

        result = cursor.fetchone()
        cursor.close()

        return result

    finally:
        conn.close()


# DASHBOARD TITLE
st.title("🎓 AI Classroom Analytics Dashboard")
st.caption("Live Camera | MySQL Records | Analytics")

st.divider()

st.subheader("📷 Live Classroom Camera")


# CAMERA BUTTONS
col1, col2 = st.columns(2)

with col1:

    if st.button("▶ Start Camera"):

        if st.session_state.camera is None:

            st.session_state.camera = cv2.VideoCapture(
                0, cv2.CAP_DSHOW
            )

        if st.session_state.camera.isOpened():

            st.session_state.camera_running = True
            st.session_state.last_saved_time = time.time()

        else:
            st.error("Camera could not open.")


with col2:

    if st.button("⏹ Stop Camera"):

        st.session_state.camera_running = False

        if st.session_state.camera is not None:
            st.session_state.camera.release()
            st.session_state.camera = None


camera_area = st.empty()
count_area = st.empty()
save_status = st.empty()


# LIVE CAMERA FRAGMENT
@st.fragment(run_every="300ms")
def live_camera():

    if not st.session_state.camera_running:
        camera_area.info("Click Start Camera to begin.")
        return

    camera = st.session_state.camera

    if camera is None or not camera.isOpened():
        camera_area.error("Camera is not available.")
        return

    success, frame = camera.read()

    if not success:
        camera_area.warning("Could not read camera frame.")
        return

    results = model(frame, verbose=False)

    total = 0

    for result in results:

        for box in result.boxes:

            if int(box.cls[0]) == 0:

                total += 1

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

    cv2.putText(
        frame,
        f"People: {total}",
        (10, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2
    )

    camera_area.image(
        cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
        channels="RGB",
        use_container_width=True
    )

    count_area.metric("Live People Count", total)

    # AUTOMATIC MYSQL SAVE EVERY 10 SECONDS
    current_time = time.time()

    if current_time - st.session_state.last_saved_time >= SAVE_INTERVAL_SECONDS:

        saved, message = save_record(total)

        st.session_state.last_saved_time = current_time

        if saved:
            save_status.success(message)
        else:
            save_status.error(message)


live_camera()


# AUTOMATIC RECORDS AND DASHBOARD REFRESH
st.divider()


@st.fragment(run_every="5s")
def records_dashboard():

    st.subheader("📋 Recent Classroom Records")

    if st.button("🔄 Refresh Records"):
        st.rerun()

    try:

        df = get_records()

        if not df.empty:
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No records available.")

        st.divider()
        st.subheader("📊 Classroom Dashboard")

        stats = get_stats()

        if stats:

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Total Records",
                stats["total_records"]
            )

            c2.metric(
                "Total People Count",
                stats["total_people"]
            )

            c3.metric(
                "Average Count",
                round(float(stats["avg_people"]), 2)
            )

            c4.metric(
                "Maximum Count",
                stats["max_people"]
            )

        if not df.empty:

            st.subheader("📈 People Count Chart")

            chart_df = df.sort_values("record_id")

            fig = px.line(
                chart_df,
                x="record_id",
                y="student_count",
                title="Classroom People Count",
                markers=True
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    except Exception as e:
        st.error(f"Dashboard Error: {e}")


records_dashboard()
