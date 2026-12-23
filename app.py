
import streamlit as st
import pandas as pd
from datetime import date
from db_connection import create_connection
import plotly.express as px

# Page Configuration
st.set_page_config(
    page_title="Job Application Tracker",
    page_icon="💼",
    layout="wide"
)

st.title("💼 Job Application Tracker")
st.write("Manage your job applications in one place.")


# Database Connection and Fetch Data
def get_data():

    conn = create_connection()

    if conn is None:
        return pd.DataFrame()

    try:
        df = pd.read_sql(
            "SELECT * FROM job_applications ORDER BY id DESC",
            conn
        )
        return df

    except Exception as error:
        st.error(f"Database Error: {error}")
        return pd.DataFrame()

    finally:
        conn.close()


# Add Job Function
def add_job(company, role, location, salary,
            applied_date, status, interview_date, link, notes):

    conn = create_connection()

    if conn is None:
        return False

    try:
        cursor = conn.cursor()

        query = """
        INSERT INTO job_applications
        (company_name, job_role, location, salary,
         applied_date, status, interview_date, job_link, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            company, role, location, salary,
            applied_date, status, interview_date,
            link, notes
        )

        cursor.execute(query, values)
        conn.commit()
        cursor.close()

        return True

    except Exception as error:
        st.error(f"Add Error: {error}")
        return False

    finally:
        conn.close()


# Update Job Function
def update_job(job_id, status, interview_date):

    conn = create_connection()

    if conn is None:
        return False

    try:
        cursor = conn.cursor()

        query = """
        UPDATE job_applications
        SET status = %s, interview_date = %s
        WHERE id = %s
        """

        cursor.execute(
            query,
            (status, interview_date, job_id)
        )

        conn.commit()
        updated = cursor.rowcount
        cursor.close()

        return updated > 0

    except Exception as error:
        st.error(f"Update Error: {error}")
        return False

    finally:
        conn.close()

# edit job
# EDIT JOB


# Delete Job Function
def delete_job(job_id):

    conn = create_connection()

    if conn is None:
        return False

    try:
        cursor = conn.cursor()

        query = """
        DELETE FROM job_applications
        WHERE id = %s
        """

        cursor.execute(query, (job_id,))
        conn.commit()

        deleted = cursor.rowcount
        cursor.close()

        return deleted > 0

    except Exception as error:
        st.error(f"Delete Error: {error}")
        return False

    finally:
        conn.close()


# Sidebar Navigation - Only Once
menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Job",
        "View Jobs",
        "Update Job",
        "Edit Job",
        "Delete Job"
    ],
    key="main_navigation"
)

# Fetch Data
df = get_data()


# DASHBOARD
if menu == "Dashboard":

    st.header("Dashboard")

    total = len(df)

    if total > 0:
        applied = (df["status"] == "Applied").sum()
        interview = (df["status"] == "Interview").sum()
        selected = (df["status"] == "Selected").sum()
        rejected = (df["status"] == "Rejected").sum()
    else:
        applied = interview = selected = rejected = 0

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Applications", total)
    c2.metric("Applied", int(applied))
    c3.metric("Interview", int(interview))
    c4.metric("Selected", int(selected))
    c5.metric("Rejected", int(rejected))


    # UPCOMING INTERVIEWS
    st.subheader("📅 Upcoming Interviews")

    if not df.empty and "interview_date" in df.columns:

        upcoming = df.copy()

        upcoming["interview_date"] = pd.to_datetime(
            upcoming["interview_date"],
            errors="coerce"
        ).dt.date

        upcoming = upcoming[
            (upcoming["status"] == "Interview") &
            (upcoming["interview_date"].notna()) &
            (upcoming["interview_date"] >= date.today())
        ].sort_values("interview_date")

        if not upcoming.empty:

            upcoming["Days Left"] = upcoming["interview_date"].apply(
                lambda x: (x - date.today()).days
            )

            st.dataframe(
                upcoming[
                    [
                        "company_name",
                        "job_role",
                        "interview_date",
                        "Days Left"
                    ]
                ],
                use_container_width=True
            )

        else:
            st.info("No upcoming interviews found.")

    else:
        st.info("No interview data available.")


    if not df.empty:

        st.subheader("Application Status Report")

        # MONTHLY APPLICATIONS REPORT
        st.subheader("📊 Monthly Applications Report")

        if not df.empty and "applied_date" in df.columns:

            monthly_data = df.copy()

            monthly_data["applied_date"] = pd.to_datetime(
                monthly_data["applied_date"],
                errors="coerce"
            )

            monthly_data = monthly_data.dropna(
                subset=["applied_date"]
            )

            monthly_data["Month"] = (
                monthly_data["applied_date"].dt.strftime("%Y-%m")
            )

            monthly_report = (
                monthly_data.groupby("Month")
                .size()
                .reset_index(name="Total Applications")
            )

            st.bar_chart(
                monthly_report.set_index("Month")
            )

        else:
            st.info("No monthly application data available.")


        st.bar_chart(df["status"].value_counts())

        st.subheader("Recent Applications")

        st.dataframe(df, use_container_width=True)

    else:
        st.info("No job applications found. Add your first job!")


# ADD JOB
elif menu == "Add Job":

    st.header("Add New Job Application")

    with st.form("job_form"):

        company = st.text_input("Company Name")
        role = st.text_input("Job Role")
        location = st.text_input("Location")

        salary = st.number_input(
            "Expected Salary (per month)",
            min_value=0.0,
            step=1000.0
        )

        applied_date = st.date_input(
            "Applied Date",
            value=date.today()
        )

        status = st.selectbox(
            "Application Status",
            ["Applied", "Interview", "Selected", "Rejected"]
        )

        interview_date = st.date_input(
            "Interview Date",
            value=None
        )

        link = st.text_input("Job Link")
        notes = st.text_area("Notes")

        submit = st.form_submit_button("Save Application")

        if submit:

            if not company.strip() or not role.strip():

                st.error("Company Name and Job Role are required.")

            else:

                success = add_job(
                    company.strip(),
                    role.strip(),
                    location.strip(),
                    salary,
                    applied_date,
                    status,
                    interview_date,
                    link.strip(),
                    notes.strip()
                )

                if success:
                    st.success("Job Application Added Successfully!")
                    st.rerun()


# VIEW JOBS
elif menu == "View Jobs":

    st.header("All Job Applications")

    if not df.empty:

        search = st.text_input("Search Company or Job Role")

        if search:

            df = df[
                df["company_name"].str.contains(
                    search, case=False, na=False
                ) |
                df["job_role"].str.contains(
                    search, case=False, na=False
                )
            ]

        st.dataframe(df, use_container_width=True)

    else:
        st.info("No applications available.")


# UPDATE JOB
elif menu == "Update Job":

    st.header("Update Application Status")

    if not df.empty:

        job_options = {
            f"{row['id']} - {row['company_name']} - {row['job_role']}":
            row["id"]
            for _, row in df.iterrows()
        }

        selected_job = st.selectbox(
            "Select Job",
            list(job_options.keys())
        )

        job_id = job_options[selected_job]

        new_status = st.selectbox(
            "New Status",
            ["Applied", "Interview", "Selected", "Rejected"]
        )

        new_interview_date = st.date_input(
            "Interview Date",
            value=None,
            key="update_interview"
        )

        if st.button("Update Application"):

            success = update_job(
                job_id,
                new_status,
                new_interview_date
            )

            if success:
                st.success("Application Updated Successfully!")
                st.rerun()
            else:
                st.warning("No changes made or job not found.")

    else:
        st.info("Add a job application first.")

# edit job

# EDIT JOB
elif menu == "Edit Job":

    st.header("Edit Job Details")

    if not df.empty:

        job_options = {
            f"{row['id']} - {row['company_name']} - {row['job_role']}": row["id"]
            for _, row in df.iterrows()
        }

        selected_job = st.selectbox(
            "Select Job to Edit",
            list(job_options.keys())
        )

        job_id = job_options[selected_job]
        job_data = df[df["id"] == job_id].iloc[0]

        with st.form("edit_job_form"):

            company = st.text_input(
                "Company Name",
                value=str(job_data["company_name"])
            )

            role = st.text_input(
                "Job Role",
                value=str(job_data["job_role"])
            )

            location = st.text_input(
                "Location",
                value=str(job_data["location"] or "")
            )

            salary = st.number_input(
                "Salary",
                min_value=0.0,
                value=float(job_data["salary"] or 0)
            )

            statuses = ["Applied", "Interview", "Selected", "Rejected"]

            current_status = str(job_data["status"])

            status_index = statuses.index(current_status) if current_status in statuses else 0

            status = st.selectbox(
                "Status",
                statuses,
                index=status_index
            )

            submit = st.form_submit_button("Save Changes")

            if submit:

                success = edit_job(
                    job_id,
                    company,
                    role,
                    location,
                    salary,
                    status
                )

                if success:
                    st.success("Job Details Updated Successfully!")
                    st.rerun()
                else:
                    st.error("Unable to update job.")

    else:
        st.info("No jobs available to edit.")



# DELETE JOB
elif menu == "Delete Job":

    st.header("Delete Job Application")

    if not df.empty:

        job_options = {
            f"{row['id']} - {row['company_name']} - {row['job_role']}":
            row["id"]
            for _, row in df.iterrows()
        }

        selected_job = st.selectbox(
            "Select Job to Delete",
            list(job_options.keys())
        )

        job_id = job_options[selected_job]

        confirm = st.checkbox(
            "I confirm that I want to delete this application."
        )

        if st.button("Delete Application", disabled=not confirm):

            success = delete_job(job_id)

            if success:
                st.success("Job Deleted Successfully!")
                st.rerun()
            else:
                st.error("Unable to delete job. Please check the database.")

    else:
        st.info("No jobs available to delete.")


# delet job function
# Edit Job Details Function
def edit_job(job_id, company, role, location, salary, status):

    conn = create_connection()

    if conn is None:
        return False

    try:
        cursor = conn.cursor()

        query = """
        UPDATE job_applications
        SET company_name = %s,
            job_role = %s,
            location = %s,
            salary = %s,
            status = %s
        WHERE id = %s
        """

        values = (
            company, role, location,
            salary, status, job_id
        )

        cursor.execute(query, values)
        conn.commit()

        updated = cursor.rowcount

        cursor.close()

        return updated > 0

    except Exception as error:
        st.error(f"Edit Error: {error}")
        return False

    finally:
        conn.close()