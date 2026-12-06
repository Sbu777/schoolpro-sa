import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import date

st.set_page_config(page_title="SchoolPro SA PRO", page_icon="🏫", layout="wide")

# --- SUPABASE ---
try:
    supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
except Exception as e:
    st.error(f"Connection Error: {e}"); st.stop()

# --- SESSION ---
if "user" not in st.session_state: st.session_state.user = None
if "role" not in st.session_state: st.session_state.role = None

# --- LOGIN ---
if not st.session_state.user:
    st.title("🏫 SchoolPro SA - PRO Login")
    tab1, tab2 = st.tabs(["👩🏾‍🏫 Teacher Login", "👑 Principal Login"])
    with tab1:
        st.write("Each teacher logs in with own username")
        u = st.text_input("Teacher Username", key="tu")
        p = st.text_input("Teacher Password", type="password", key="tp")
        if st.button("Login as Teacher", use_container_width=True):
            try:
                r = supabase.table("teachers").select("*").eq("username", u).eq("password", p).execute()
                if r.data:
                    st.session_state.user = r.data[0]
                    st.session_state.role = "teacher"
                    st.rerun()
                else: st.error("Wrong username / password")
            except Exception as e: st.error(f"REAL ERROR: {e}")
    with tab2:
        pwd = st.text_input("Principal Password", type="password")
        if st.button("Login as Principal", use_container_width=True):
            correct = st.secrets.get("ADMIN_PASSWORD", "Kagisoleonel.777")
            if pwd == correct:
                st.session_state.user = {"name": "Principal", "subject": "All", "grade": "All"}
                st.session_state.role = "principal"
                st.rerun()
            else: st.error("Wrong password")
    st.stop()

user = st.session_state.user
role = st.session_state.role
is_principal = role == "principal"

st.sidebar.title(f"Hello, {user['name']} 👋")
st.sidebar.write(f"Role: {role.upper()} | Subject: {user.get('subject','')}")
if is_principal:
    menu = st.sidebar.radio("Go to:", ["📊 Principal Dashboard", "👩🏾‍🎓 Learners", "👤 Learner Profiling", "✅ Attendance", "📝 Marks", "💰 Fees", "👩🏾‍🏫 Teachers", "📢 Post Moderation", "🔍 Debug"])
else:
    menu = st.sidebar.radio("My Dashboard:", ["📊 My Dashboard", "👩🏾‍🎓 My Learners", "👤 Learner Profiling", "✅ Attendance", "📝 Marks", "📢 My Posts"])

# --- HELPERS ---
def get_learners():
    try:
        q = supabase.table("school_learners").select("*").order("created_at", desc=True)
        if not is_principal and user.get("grade") != "All":
            # Teacher sees only their grade
            q = q.eq("grade", user["grade"])
        return q.execute().data
    except Exception as e:
        st.error(f"REAL ERROR: {e}"); return []

# --- DASHBOARD ---
if menu in ["📊 Principal Dashboard", "📊 My Dashboard", "📊 Dashboard"]:
    st.title(f"📊 {user['name']} Dashboard")
    st.info(f"Subject: {user.get('subject')} | Grade: {user.get('grade')}")
    learners = get_learners()
    c1, c2, c3 = st.columns(3)
    c1.metric("My Learners", len(learners))
    try:
        marks = supabase.table("school_marks").select("*").execute().data
        if not is_principal:
            marks = [m for m in marks if m.get("subject") == user.get("subject")]
        avg = sum([m["mark"] for m in marks])/len(marks) if marks else 0
        c2.metric(f"Avg - {user.get('subject')}", f"{avg:.1f}%")
        att = supabase.table("school_attendance").select("*").execute().data
        present = len([a for a in att if a.get("status")=="Present"])
        c3.metric("Present Records", present)
        if learners:
            st.subheader("My Learners")
            st.dataframe(pd.DataFrame(learners), use_container_width=True)
        if marks:
            st.subheader(f"Marks - {user.get('subject')}")
            st.bar_chart(pd.DataFrame(marks), x="subject", y="mark")
    except Exception as e: st.error(f"REAL ERROR: {e}")

# --- LEARNERS ---
elif menu in ["👩🏾‍🎓 Learners", "👩🏾‍🎓 My Learners"]:
    st.title("👩🏾‍🎓 Learners")
    col1, col2 = st.columns([1, 1.5])
    with col1:
        st.subheader("Add Learner")
        fn = st.text_input("Full Name *")
        gr = st.selectbox("Grade", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
        cn = st.text_input("Class", value="8A")
        pp = st.text_input("Parent Phone")
        pn = st.text_input("Parent Name")
        notes = st.text_area("Notes / Profiling")
        beh = st.selectbox("Behaviour", ["Excellent","Good","Needs Attention","At Risk"])
        if st.button("➕ Add Learner", type="primary", use_container_width=True):
            if not fn.strip(): st.warning("Enter name")
            else:
                try:
                    supabase.table("school_learners").insert({"full_name": fn.strip(), "grade": gr, "class_name": cn, "parent_phone": pp, "parent_name": pn, "notes": notes, "behaviour": beh}).execute()
                    st.success("Added!"); st.rerun()
                except Exception as e: st.error(f"REAL ERROR: {e}")
    with col2:
        data = get_learners()
        if data: st.dataframe(pd.DataFrame(data), use_container_width=True)
        else: st.info("No learners for your grade yet.")

# --- LEARNER PROFILING ---
elif menu == "👤 Learner Profiling":
    st.title("👤 Learner Profiling - Full Profile")
    learners = get_learners()
    if not learners: st.info("No learners yet.")
    else:
        m = {f"{l['full_name']} - {l['grade']}": l for l in learners}
        sel = st.selectbox("Select Learner", list(m.keys()))
        L = m[sel]
        st.divider()
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown("### 👤 Profile")
            st.write(f"**Name:** {L['full_name']}")
            st.write(f"**Grade:** {L['grade']} {L.get('class_name','')}")
            st.write(f"**Parent:** {L.get('parent_name','')} - {L.get('parent_phone','')}")
            st.write(f"**Behaviour:** {L.get('behaviour','Good')}")
            st.write(f"**Notes:** {L.get('notes','-')}")
            new_note = st.text_area("Update Notes / Profiling", value=L.get('notes',''))
            new_beh = st.selectbox("Update Behaviour", ["Excellent","Good","Needs Attention","At Risk"], index=0)
            if st.button("Save Profile"):
                try:
                    supabase.table("school_learners").update({"notes": new_note, "behaviour": new_beh}).eq("id", L['id']).execute()
                    st.success("Profile updated!"); st.rerun()
                except Exception as e: st.error(f"REAL ERROR: {e}")
        with c2:
            st.markdown("### 📊 Performance")
            try:
                mk = supabase.table("school_marks").select("*").eq("learner_id", L['id']).execute().data
                at = supabase.table("school_attendance").select("*").eq("learner_id", L['id']).execute().data
                fe = supabase.table("school_fees").select("*").eq("learner_id", L['id']).execute().data
                if mk:
                    st.write("**Marks:**"); st.dataframe(pd.DataFrame(mk), use_container_width=True)
                    st.bar_chart(pd.DataFrame(mk), x="subject", y="mark")
                else: st.info("No marks yet")
                if at:
                    total = len(at); pres = len([a for a in at if a['status']=='Present'])
                    st.write(f"**Attendance:** {pres}/{total} Present = {pres/total*100:.0f}%")
                    st.dataframe(pd.DataFrame(at), use_container_width=True)
                if fe:
                    total_paid = sum([f['amount'] for f in fe])
                    st.write(f"**Total Fees Paid:** R{total_paid}")
                    st.dataframe(pd.DataFrame(fe), use_container_width=True)
            except Exception as e: st.error(f"REAL ERROR: {e}")

# --- ATTENDANCE ---
elif menu == "✅ Attendance":
    st.title("✅ Attendance")
    learners = get_learners()
    d = st.date_input("Date", value=date.today())
    for l in learners:
        c1, c2 = st.columns([3, 1])
        c1.write(f"{l['full_name']} - {l['grade']}")
        status = c2.selectbox("Status", ["Present","Absent","Late"], key=f"att_{l['id']}")
        if c2.button("Save", key=f"b_{l['id']}"):
            try:
                supabase.table("school_attendance").insert({"learner_id": l['id'], "date": str(d), "status": status}).execute()
                st.success(f"Saved {l['full_name']}")
            except Exception as e: st.error(f"REAL ERROR: {e}")

# --- MARKS ---
elif menu == "📝 Marks":
    st.title(f"📝 Marks - {user.get('subject')}")
    learners = get_learners()
    if learners:
        lm = {l['full_name']: l['id'] for l in learners}
        sel = st.selectbox("Learner", list(lm.keys()))
        subj = st.text_input("Subject", value=user.get('subject') if not is_principal else "Maths")
        term = st.selectbox("Term", ["Term 1","Term 2","Term 3","Term 4"])
        mark = st.number_input("Mark /100", 0, 100, 50)
        if st.button("Save Mark"):
            try:
                supabase.table("school_marks").insert({"learner_id": lm[sel], "subject": subj, "term": term, "mark": mark}).execute()
                st.success("Mark saved!")
            except Exception as e: st.error(f"REAL ERROR: {e}")
        try:
            rec = supabase.table("school_marks").select("*").order("created_at", desc=True).limit(50).execute()
            if rec.data: st.dataframe(pd.DataFrame(rec.data), use_container_width=True)
        except Exception as e: st.error(f"REAL ERROR: {e}")

# --- FEES ---
elif menu == "💰 Fees":
    st.title("💰 Fees (Principal Only)")
    learners = get_learners()
    if learners:
        lm = {l['full_name']: l['id'] for l in learners}
        sel = st.selectbox("Learner", list(lm.keys()))
        amt = st.number_input("Amount (R)", 0.0, 10000.0, 500.0)
        meth = st.selectbox("Method", ["Cash","EFT","Card"])
        if st.button("Record Payment"):
            try:
                supabase.table("school_fees").insert({"learner_id": lm[sel], "amount": amt, "method": meth, "status": "Paid"}).execute()
                st.success("Payment recorded!")
            except Exception as e: st.error(f"REAL ERROR: {e}")

# --- TEACHERS (Principal) ---
elif menu == "👩🏾‍🏫 Teachers":
    st.title("👩🏾‍🏫 Manage Teachers")
    st.subheader("Add New Teacher")
    n = st.text_input("Teacher Name"); un = st.text_input("Username (for login)"); pw = st.text_input("Password", type="password")
    sub = st.selectbox("Subject", ["Maths","English","Life Sciences","Geography","History","Accounting","Physical Sciences","Sepedi","isiZulu"])
    gr = st.selectbox("Grade Teaching", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12","All"])
    if st.button("Add Teacher"):
        try:
            supabase.table("teachers").insert({"name": n, "username": un, "password": pw, "subject": sub, "grade": gr}).execute()
            st.success(f"Teacher {n} added! Username: {un}")
            st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")
    try:
        t = supabase.table("teachers").select("*").execute()
        if t.data: st.dataframe(pd.DataFrame(t.data), use_container_width=True)
    except Exception as e: st.error(f"REAL ERROR: {e}")

# --- POST MODERATION ---
elif menu in ["📢 Post Moderation", "📢 My Posts"]:
    st.title("📢 Post Moderation Tool")
    st.write("Format: Teacher creates → Principal Approves / Rejects → Approved posts go public")
    # Create Post
    st.subheader("✍️ Create New Post")
    title = st.text_input("Post Title")
    cat = st.selectbox("Category", ["Announcement","Event","Sports","Exam","Holiday","General"])
    content = st.text_area("Post Content")
    if st.button("Submit for Approval"):
        try:
            supabase.table("school_posts").insert({"author": user['name'], "title": title, "content": content, "category": cat, "status": "Pending"}).execute()
            st.success("Submitted! Waiting for Principal approval.")
            st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")
    st.divider()
    # Show Posts
    try:
        posts = supabase.table("school_posts").select("*").order("created_at", desc=True).execute().data
        # Tabs by status
        for status in ["Pending", "Approved", "Rejected"]:
            st.subheader(f"{status} Posts")
            filt = [p for p in posts if p['status']==status]
            if not filt: st.info(f"No {status} posts")
            for p in filt:
                with st.expander(f"{p['title']} - by {p['author']} ({p['category']})"):
                    st.write(p['content'])
                    st.caption(f"Date: {p['created_at']} | Status: {p['status']}")
                    if is_principal and p['status']=="Pending":
                        c1, c2 = st.columns(2)
                        if c1.button("✅ Approve", key=f"ap_{p['id']}"):
                            supabase.table("school_posts").update({"status": "Approved"}).eq("id", p['id']).execute(); st.rerun()
                        if c2.button("❌ Reject", key=f"rj_{p['id']}"):
                            supabase.table("school_posts").update({"status": "Rejected"}).eq("id", p['id']).execute(); st.rerun()
    except Exception as e: st.error(f"REAL ERROR: {e}")

# --- DEBUG ---
elif menu == "🔍 Debug":
    st.title("🔍 Debug")
    if st.button("Test Connection"):
        try:
            r = supabase.table("school_learners").select("id").limit(1).execute()
            st.success(f"✅ Connected! {r.data}")
        except Exception as e: st.error(f"REAL ERROR: {e}")

if st.sidebar.button("Logout"):
    st.session_state.user = None; st.session_state.role = None; st.rerun()
