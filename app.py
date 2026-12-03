import streamlit as st
import requests
import pandas as pd
import io, csv
from datetime import date

URL = st.secrets["SUPABASE_URL"]
KEY = st.secrets["SUPABASE_KEY"]
ADMIN_PW = st.secrets["ADMIN_PASSWORD"]
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def get(t, q="select=*"):
    try:
        r = requests.get(f"{URL}/rest/v1/{t}?{q}", headers=H, timeout=15)
        j = r.json()
        return j if isinstance(j, list) else []
    except: return []

def post(t, d):
    try:
        r = requests.post(f"{URL}/rest/v1/{t}", headers=H, json=d, timeout=15)
        return r.status_code in [200,201]
    except: return False

st.set_page_config(page_title="SchoolPro SA", page_icon="🏫")
st.title("🏫 SchoolPro SA")
st.subheader("By Sbusiso Malambe | WhatsApp 0761156354")
st.success("Attendance + Marks + Fees - All On Your Phone! 1 MONTH FREE TRIAL, then R199/month per school.")
st.caption("© 2026 Sbusiso Malambe | For Principals, Teachers, SGB")

menu = st.sidebar.selectbox("Menu", ["📋 Attendance", "📝 Add Learner", "📊 Marks & Reports", "💰 Fees Tracker", "👑 Admin - View All"])
st.sidebar.caption("Insika High School Pilot - Tjakastad")

# --- ADD LEARNER ---
if menu == "📝 Add Learner":
    st.header("📝 Add New Learner")
    name = st.text_input("Learner Full Name *")
    grade = st.selectbox("Grade", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
    class_name = st.text_input("Class - e.g. 10A, 8B")
    parent = st.text_input("Parent WhatsApp - e.g. 0761156354")
    if st.button("✅ SAVE LEARNER", type="primary"):
        if not name: st.error("Enter learner name!")
        elif post("school_learners", {"full_name": name, "grade": grade, "class_name": class_name, "parent_phone": parent}):
            st.success(f"{name} added! 🎉"); st.balloons()
        else: st.error("Failed - Check Supabase table!")

# --- ATTENDANCE ---
if menu == "📋 Attendance":
    st.header("📋 Daily Attendance")
    learners = get("school_learners", "select=*&order=full_name.asc")
    today = str(date.today())
    st.write(f"**Date:** {today}")
    if not learners:
        st.warning("No learners yet. Go to Add Learner first!")
    else:
        grade_filter = st.selectbox("Filter by Grade", ["All"] + sorted(list(set([l.get('grade','') for l in learners]))))
        show = learners if grade_filter=="All" else [l for l in learners if l.get('grade')==grade_filter]
        for l in show:
            c1, c2, c3 = st.columns([2,1,1])
            c1.write(f"**{l.get('full_name')}** - {l.get('grade')} {l.get('class_name')}")
            if c2.button("✅ Present", key=f"p{l.get('id')}"):
                post("school_attendance", {"learner_name": l.get('full_name'), "grade": l.get('grade'), "date": today, "status": "Present"})
                st.success(f"{l.get('full_name')} - Present")
            if c3.button("❌ Absent", key=f"a{l.get('id')}"):
                post("school_attendance", {"learner_name": l.get('full_name'), "grade": l.get('grade'), "date": today, "status": "Absent"})
                st.error(f"{l.get('full_name')} - Absent - Tell Parent: {l.get('parent_phone')}")
        # Today's summary
        att = get("school_attendance", f"select=*&date=eq.{today}")
        if att:
            present = len([a for a in att if a.get('status')=='Present'])
            absent = len([a for a in att if a.get('status')=='Absent'])
            st.divider()
            c1,c2,c3 = st.columns(3)
            c1.metric("Present Today", present); c2.metric("Absent Today", absent); c3.metric("Total Marked", len(att))

# --- MARKS ---
if menu == "📊 Marks & Reports":
    st.header("📊 Marks & Reports")
    learners = get("school_learners", "select=*&order=full_name.asc")
    names = [l.get('full_name') for l in learners] if learners else ["No learners yet"]
    learner = st.selectbox("Learner", names)
    subject = st.selectbox("Subject", ["Maths","English","Life Sciences","Accounting","History","Geography","Physical Sciences","Life Orientation","IsiZulu","Other"])
    mark = st.number_input("Mark Got", min_value=0, max_value=100, value=50)
    total = st.number_input("Total Marks", min_value=1, max_value=100, value=100)
    if st.button("✅ SAVE MARK", type="primary"):
        if post("school_marks", {"learner_name": learner, "subject": subject, "mark": mark, "total": total}):
            pct = round(mark/total*100,1)
            st.success(f"{learner} - {subject}: {mark}/{total} = {pct}%")
    st.divider()
    marks = get("school_marks", "select=*&order=created_at.desc")
    if marks:
        df = pd.DataFrame(marks)
        df['%'] = round(df['mark']/df['total']*100,1)
        st.dataframe(df[['learner_name','subject','mark','total','%']])
        st.bar_chart(df.groupby('learner_name')['%'].mean())

# --- FEES ---
if menu == "💰 Fees Tracker":
    st.header("💰 Fees / Trip / Fundraising Tracker")
    learners = get("school_learners", "select=*&order=full_name.asc")
    names = [l.get('full_name') for l in learners] if learners else ["No learners yet"]
    learner = st.selectbox("Learner", names)
    item = st.selectbox("What For?", ["School Fees","Trip Money","Matric Dance","Uniform","Stationery","Fundraising","Other"])
    amount = st.number_input("Amount R", min_value=0, value=100)
    status = st.selectbox("Paid?", ["Paid","Not Paid","Part Paid"])
    if st.button("✅ SAVE PAYMENT", type="primary"):
        if post("school_fees", {"learner_name": learner, "item": item, "amount": amount, "paid_status": status}):
            st.success(f"{learner} - {item} R{amount} - {status}")
    st.divider()
    fees = get("school_fees", "select=*&order=created_at.desc")
    if fees:
        df = pd.DataFrame(fees)
        c1,c2 = st.columns(2)
        c1.metric("Total Collected (Paid)", f"R{df[df['paid_status']=='Paid']['amount'].sum()}")
        c2.metric("Still Owed (Not Paid)", f"R{df[df['paid_status']=='Not Paid']['amount'].sum()}")
        st.dataframe(df[['learner_name','item','amount','paid_status']])

# --- ADMIN ---
if menu == "👑 Admin - View All":
    st.header("👑 Admin - Boss Control")
    pw = st.text_input("Admin Password", type="password")
    if st.button("Login"):
        if pw == ADMIN_PW: st.session_state.admin=True; st.rerun()
        else: st.error("Wrong password")
    if st.session_state.get("admin"):
        learners = get("school_learners"); att = get("school_attendance"); marks = get("school_marks"); fees = get("school_fees")
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Learners", len(learners)); c2.metric("Attendance Records", len(att)); c3.metric("Marks", len(marks)); c4.metric("Fees Records", len(fees))
        st.subheader("All Learners")
        for l in learners: st.write(f"{l.get('full_name')} | {l.get('grade')} {l.get('class_name')} | Parent: {l.get('parent_phone')}")
        # CSV Download
        buf = io.StringIO(); w = csv.writer(buf); w.writerow(["Name","Grade","Class","Parent"])
        for l in learners: w.writerow([l.get('full_name'), l.get('grade'), l.get('class_name'), l.get('parent_phone')])
        st.download_button("Download Learners CSV", data=buf.getvalue(), file_name="learners.csv", mime="text/csv")

st.caption("© 2026 Sbusiso Malambe | WhatsApp 0761156354 | SchoolPro SA - 1 MONTH FREE TRIAL")
