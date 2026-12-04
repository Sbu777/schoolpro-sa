import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import date

st.set_page_config(page_title="SchoolPro SA", page_icon="🏫", layout="wide")

# --- LOGIN ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🏫 SchoolPro SA - Login")
    st.write("Welcome, Principal / Teacher")
    pwd = st.text_input("Enter Admin Password", type="password")
    if st.button("Login", use_container_width=True):
        try:
            correct = st.secrets["ADMIN_PASSWORD"]
        except:
            correct = "Kagisoleonel.777"
        if pwd == correct:
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Wrong password")
    st.stop()

# --- SUPABASE CONNECTION ---
try:
    URL = st.secrets["SUPABASE_URL"]
    KEY = st.secrets["SUPABASE_KEY"]
    supabase = create_client(URL, KEY)
except Exception as e:
    st.error(f"CONNECTION ERROR - Secrets problem: {e}")
    st.stop()

st.sidebar.title("🏫 SchoolPro SA")
st.sidebar.write("Mbombela | Mpumalanga")
menu = st.sidebar.radio("Go to:", ["📊 Dashboard", "👩🏾‍🎓 Learners", "✅ Attendance", "📝 Marks", "💰 Fees", "🔍 Debug"])

# --- DASHBOARD ---
if menu == "📊 Dashboard":
    st.title("📊 Dashboard")
    try:
        learners = supabase.table("school_learners").select("*").execute()
        total = len(learners.data) if learners.data else 0
        st.metric("Total Learners", total)
        if total > 0:
            df = pd.DataFrame(learners.data)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No learners yet. Add one in Learners tab.")
    except Exception as e:
        st.error(f"REAL ERROR loading dashboard: {e}")

# --- LEARNERS ---
elif menu == "👩🏾‍🎓 Learners":
    st.title("👩🏾‍🎓 Learners")
    col1, col2 = st.columns([1, 1.5])

    with col1:
        st.subheader("Add New Learner")
        full_name = st.text_input("Full Name *")
        grade = st.selectbox("Grade", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
        class_name = st.text_input("Class (e.g. 8A)", value="8A")
        parent_phone = st.text_input("Parent Phone")
        parent_name = st.text_input("Parent Name")

        if st.button("➕ Add Learner", use_container_width=True, type="primary"):
            if not full_name.strip():
                st.warning("Please enter Full Name")
            else:
                try:
                    data = {
                        "full_name": full_name.strip(),
                        "grade": grade,
                        "class_name": class_name.strip(),
                        "parent_phone": parent_phone.strip(),
                        "parent_name": parent_name.strip()
                    }
                    res = supabase.table("school_learners").insert(data).execute()
                    st.success(f"✅ {full_name} added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"REAL ERROR: {e}")
                    st.info("Copy this error and send to me. Do NOT guess.")

    with col2:
        st.subheader("All Learners")
        try:
            res = supabase.table("school_learners").select("*").order("created_at", desc=True).execute()
            if res.data:
                df = pd.DataFrame(res.data)
                st.dataframe(df, use_container_width=True)
                # Delete
                to_del = st.selectbox("Delete learner:", ["-- Select --"] + [f"{r['id']} - {r['full_name']}" for r in res.data])
                if to_del != "-- Select --" and st.button("🗑️ Delete Selected"):
                    lid = int(to_del.split(" - ")[0])
                    supabase.table("school_learners").delete().eq("id", lid).execute()
                    st.success("Deleted")
                    st.rerun()
            else:
                st.info("No learners yet.")
        except Exception as e:
            st.error(f"REAL ERROR loading learners: {e}")

# --- ATTENDANCE ---
elif menu == "✅ Attendance":
    st.title("✅ Attendance")
    try:
        learners = supabase.table("school_learners").select("id,full_name,grade,class_name").execute().data
    except Exception as e:
        st.error(f"REAL ERROR: {e}")
        learners = []
    if not learners:
        st.info("Add learners first.")
    else:
        d = st.date_input("Date", value=date.today())
        for l in learners:
            c1, c2 = st.columns([3, 1])
            c1.write(f"{l['full_name']} - {l['grade']} {l.get('class_name','')}")
            status = c2.selectbox("Status", ["Present","Absent","Late"], key=f"att_{l['id']}")
            if c2.button("Save", key=f"btn_{l['id']}"):
                try:
                    supabase.table("school_attendance").insert({"learner_id": l['id'], "date": str(d), "status": status}).execute()
                    st.success(f"Saved for {l['full_name']}")
                except Exception as e:
                    st.error(f"REAL ERROR: {e}")
        st.divider()
        st.subheader("Attendance Records")
        try:
            rec = supabase.table("school_attendance").select("*").order("date", desc=True).limit(50).execute()
            if rec.data:
                st.dataframe(pd.DataFrame(rec.data), use_container_width=True)
        except Exception as e:
            st.error(f"REAL ERROR: {e}")

# --- MARKS ---
elif menu == "📝 Marks":
    st.title("📝 Marks")
    try:
        learners = supabase.table("school_learners").select("id,full_name").execute().data
    except Exception as e:
        st.error(f"REAL ERROR: {e}")
        learners = []
    if learners:
        learner_map = {l['full_name']: l['id'] for l in learners}
        sel = st.selectbox("Learner", list(learner_map.keys()))
        subject = st.selectbox("Subject", ["Maths","English","Life Sciences","Geography","History","Accounting","Physical Sciences","Sepedi","isiZulu"])
        term = st.selectbox("Term", ["Term 1","Term 2","Term 3","Term 4"])
        mark = st.number_input("Mark /100", 0, 100, 50)
        if st.button("Save Mark", use_container_width=True):
            try:
                supabase.table("school_marks").insert({"learner_id": learner_map[sel], "subject": subject, "term": term, "mark": mark}).execute()
                st.success("Mark saved!")
            except Exception as e:
                st.error(f"REAL ERROR: {e}")
        try:
            rec = supabase.table("school_marks").select("*").order("created_at", desc=True).limit(50).execute()
            if rec.data:
                st.dataframe(pd.DataFrame(rec.data), use_container_width=True)
        except Exception as e:
            st.error(f"REAL ERROR: {e}")

# --- FEES ---
elif menu == "💰 Fees":
    st.title("💰 Fees")
    try:
        learners = supabase.table("school_learners").select("id,full_name").execute().data
    except Exception as e:
        st.error(f"REAL ERROR: {e}")
        learners = []
    if learners:
        learner_map = {l['full_name']: l['id'] for l in learners}
        sel = st.selectbox("Learner", list(learner_map.keys()))
        amount = st.number_input("Amount Paid (R)", 0.0, 10000.0, 500.0)
        method = st.selectbox("Method", ["Cash","EFT","Card"])
        if st.button("Record Payment", use_container_width=True):
            try:
                supabase.table("school_fees").insert({"learner_id": learner_map[sel], "amount": amount, "method": method, "status": "Paid"}).execute()
                st.success("Payment recorded!")
            except Exception as e:
                st.error(f"REAL ERROR: {e}")
        try:
            rec = supabase.table("school_fees").select("*").order("created_at", desc=True).limit(50).execute()
            if rec.data:
                st.dataframe(pd.DataFrame(rec.data), use_container_width=True)
        except Exception as e:
            st.error(f"REAL ERROR: {e}")

# --- DEBUG ---
elif menu == "🔍 Debug":
    st.title("🔍 Debug - Connection Test")
    st.write("URL:", URL[:30] + "...")
    st.write("KEY starts with:", KEY[:15] + "...")
    st.write("KEY length:", len(KEY))
    if st.button("Test Connection"):
        try:
            r = supabase.table("school_learners").select("id").limit(1).execute()
            st.success(f"✅ Connected! Data: {r.data}")
        except Exception as e:
            st.error(f"REAL ERROR: {e}")

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.rerun()
