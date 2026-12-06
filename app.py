import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import date
import io, base64
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(page_title="SchoolPro SA PRO", page_icon="🏫", layout="wide")
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
if "user" not in st.session_state: st.session_state.user=None
if "role" not in st.session_state: st.session_state.role=None

if not st.session_state.user:
    st.title("🏫 SchoolPro SA - Login")
    t1,t2,t3 = st.tabs(["👩🏾‍🏫 Teacher","🛡️ Administrator","👩🏾‍🎓 Learner"])
    with t1:
        u=st.text_input("Teacher Username",key="tu"); p=st.text_input("Password",type="password",key="tp")
        if st.button("Login as Teacher"):
            r=supabase.table("teachers").select("*").eq("username",u).eq("password",p).execute()
            if r.data: st.session_state.user=r.data[0]; st.session_state.role="teacher"; st.rerun()
            else: st.error("Wrong login")
    with t2:
        pwd=st.text_input("Administrator Password",type="password")
        if st.button("Login as Administrator"):
            if pwd==st.secrets.get("ADMIN_PASSWORD","Kagisoleonel.777"):
                st.session_state.user={"name":"Administrator","subject":"All","grade":"All"}; st.session_state.role="admin"; st.rerun()
            else: st.error("Wrong password")
    with t3:
        lu=st.text_input("Learner Username",key="lu"); lp=st.text_input("Learner Password",type="password",key="lp")
        st.info("Username = e.g. sfiso123. Teacher creates it.")
        if st.button("Login as Learner"):
            r=supabase.table("school_learners").select("*").eq("username",lu).eq("password",lp).execute()
            if r.data: st.session_state.user=r.data[0]; st.session_state.role="learner"; st.rerun()
            else: st.error("Wrong learner login. Ask teacher.")
    st.stop()

user=st.session_state.user; role=st.session_state.role
is_admin=role=="admin"; is_teacher=role=="teacher"; is_learner=role=="learner"
st.sidebar.title(f"Hello, {user.get('name',user.get('full_name'))} 👋")
st.sidebar.write(f"{role.upper()} - {'FULL CONTROL' if is_admin else ''}")
if is_admin:
    menu=st.sidebar.radio("Admin Control:",["📊 Dashboard","👩🏾‍🎓 Learners","👤 Learner Profiling","✅ Attendance","📝 Marks + Stats + PDF","📚 Tasks","💰 Fees","👩🏾‍🏫 Teachers","📢 Post Moderation"])
elif is_teacher:
    menu=st.sidebar.radio("My Dashboard:",["📊 My Dashboard","👩🏾‍🎓 My Learners","👤 Learner Profiling","✅ Attendance","📝 Marks + Stats + PDF","📚 Give Task","📢 My Posts"])
else:
    menu=st.sidebar.radio("My Learning:",["📊 My Dashboard","📚 My Tasks","📝 My Marks + Report","📢 School Posts"])

def get_learners():
    try:
        q=supabase.table("school_learners").select("*").order("created_at",desc=True)
        if is_teacher: q=q.eq("grade",user["grade"])
        return q.execute().data
    except Exception as e: st.error(f"REAL ERROR: {e}"); return []

def build_pdf(df, teacher_name, subject, avg, high, low, pass_rate, learner_name="All"):
    buffer=io.BytesIO(); doc=SimpleDocTemplate(buffer,pagesize=A4,topMargin=20*mm,bottomMargin=20*mm)
    styles=getSampleStyleSheet(); story=[]
    story.append(Paragraph(f"<b>SchoolPro SA - Marks Report - {learner_name}</b>",styles['Title']))
    story.append(Paragraph(f"Teacher: {teacher_name} | Subject: {subject} | Date: {date.today()}",styles['Normal'])); story.append(Spacer(1,12))
    stats=[["Total","Average","Highest","Lowest","Pass Rate"],[str(len(df)),f"{avg:.1f}%",f"{high:.0f}%",f"{low:.0f}%",f"{pass_rate:.0f}%"]]
    tt=Table(stats,colWidths=[30*mm]*5); tt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e79')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('GRID',(0,0),(-1,-1),0.5,colors.grey)]))
    story.append(tt); story.append(Spacer(1,12))
    rows=[["Learner","Subject","Term","Task Type","Task Name","Mark %"]]
    for _,r in df.iterrows(): rows.append([str(r.get('learner_name',''))[:20],str(r.get('subject','')),str(r.get('term','')),str(r.get('task_type','')),str(r.get('task_name',''))[:20],f"{r.get('mark',0):.0f}%"])
    t2=Table(rows,colWidths=[32*mm,22*mm,20*mm,25*mm,32*mm,20*mm],repeatRows=1); t2.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e79')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),0.5,colors.grey),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f2f2')])]))
    story.append(t2); doc.build(story); buffer.seek(0); return buffer

# --- DASHBOARDS ---
if menu in ["📊 Dashboard", "📊 My Dashboard"]:
    if is_learner:
        st.title(f"📊 Welcome, {user['full_name']} 👋")
        st.info(f"Grade: {user['grade']} | Class: {user.get('class_name','')}")
        try:
            mk = supabase.table("school_marks").select("*").eq("learner_id", user['id']).execute().data
            at = supabase.table("school_attendance").select("*").eq("learner_id", user['id']).execute().data
            c1, c2, c3 = st.columns(3)
            avg = sum([m['mark'] for m in mk])/len(mk) if mk else 0
            c1.metric("My Average", f"{avg:.1f}%"); c2.metric("Total Tasks Marked", len(mk))
            pres = len([a for a in at if a['status']=='Present']) if at else 0
            c3.metric("Attendance", f"{pres}/{len(at)} Present" if at else "No record")
            if mk:
                st.subheader("📈 My Performance"); st.bar_chart(pd.DataFrame(mk), x="task_type", y="mark"); st.dataframe(pd.DataFrame(mk), use_container_width=True)
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        st.title(f"📊 Dashboard - {user.get('name')} {'🛡️ ADMIN - FULL CONTROL' if is_admin else ''}")
        learners = get_learners(); st.metric("My Learners", len(learners))
        if learners: st.dataframe(pd.DataFrame(learners), use_container_width=True)

elif menu in ["👩🏾‍🎓 Learners", "👩🏾‍🎓 My Learners"]:
    st.title("👩🏾‍🎓 Learners - Add Login Too")
    fn = st.text_input("Full Name *")
    gr = st.selectbox("Grade", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
    cn = st.text_input("Class", value="8A")
    un = st.text_input("Learner Username *", placeholder="e.g. sfiso123 - no spaces")
    pw = st.text_input("Learner Password *", placeholder="e.g. 1234")
    pp = st.text_input("Parent Phone"); pn = st.text_input("Parent Name")
    if st.button("➕ Add Learner + Login", type="primary"):
        if not fn or not un or not pw: st.warning("Fill Name + Username + Password")
        else:
            try:
                supabase.table("school_learners").insert({"full_name": fn, "grade": gr, "class_name": cn, "username": un, "password": pw, "parent_phone": pp, "parent_name": pn}).execute()
                st.success(f"Added {fn}! Login: {un} / {pw}"); st.rerun()
            except Exception as e: st.error(f"REAL ERROR: {e}")
    st.divider(); st.subheader("📋 All Learners - Delete / Manage")
    data = get_learners()
    if data:
        for l in data:
            c1,c2,c3 = st.columns([3,1,1])
            c1.write(f"**{l['full_name']}** - {l['grade']} | Login: {l.get('username','-')} / {l.get('password','-')}")
            if is_admin:
                if c2.button("🗑️ Delete Learner", key=f"del_l_{l['id']}"):
                    supabase.table("school_learners").delete().eq("id", l['id']).execute(); st.success(f"Deleted {l['full_name']}"); st.rerun()
                if c3.button("✏️ Reset Password to 1234", key=f"reset_l_{l['id']}"):
                    supabase.table("school_learners").update({"password":"1234"}).eq("id", l['id']).execute(); st.success("Password reset to 1234"); st.rerun()
            elif is_teacher:
                if c2.button("🗑️ Remove", key=f"del_l2_{l['id']}"):
                    supabase.table("school_learners").delete().eq("id", l['id']).execute(); st.success("Removed"); st.rerun()

elif menu == "👤 Learner Profiling":
    st.title("👤 Learner Profiling")
    learners = get_learners()
    if learners:
        m = {f"{l['full_name']}": l for l in learners}
        sel = st.selectbox("Select Learner", list(m.keys())); L = m[sel]
        st.write(f"**{L['full_name']} - {L['grade']}** | Login: {L.get('username','-')} / {L.get('password','-')} | Parent: {L.get('parent_name','')}")
        if is_admin and st.button(f"🗑️ DELETE {L['full_name']} PERMANENTLY", type="primary"):
            supabase.table("school_learners").delete().eq("id", L['id']).execute(); st.success("Deleted!"); st.rerun()
        try:
            mk = supabase.table("school_marks").select("*").eq("learner_id", L['id']).execute().data
            if mk:
                df = pd.DataFrame(mk); st.bar_chart(df, x="task_type", y="mark"); st.dataframe(df, use_container_width=True)
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu == "✅ Attendance":
    st.title("✅ Attendance")
    learners = get_learners(); d = st.date_input("Date", value=date.today())
    for l in learners:
        c1, c2 = st.columns([3,1]); c1.write(l['full_name'])
        stt = c2.selectbox("Status", ["Present","Absent","Late"], key=f"att_{l['id']}")
        if c2.button("Save", key=f"b_{l['id']}"):
            supabase.table("school_attendance").insert({"learner_id": l['id'], "date": str(d), "status": stt}).execute(); st.success("Saved")

elif menu in ["📝 Marks + Stats + PDF", "📝 My Marks + Report"]:
    if is_learner:
        st.title("📝 My Marks + Report")
        try:
            mk = supabase.table("school_marks").select("*").eq("learner_id", user['id']).execute().data
            if not mk: st.info("No marks yet. Your teacher will add them.")
            else:
                df = pd.DataFrame(mk); df['learner_name']=user['full_name']
                avg=df['mark'].mean(); high=df['mark'].max(); low=df['mark'].min(); pr=len(df[df['mark']>=40])/len(df)*100
                c1,c2,c3,c4=st.columns(4); c1.metric("Average",f"{avg:.1f}%"); c2.metric("Highest",f"{high:.0f}%"); c3.metric("Lowest",f"{low:.0f}%"); c4.metric("Pass Rate",f"{pr:.0f}%")
                st.bar_chart(df, x="task_type", y="mark"); st.dataframe(df, use_container_width=True)
                pdf=build_pdf(df, "Teacher", "All", avg, high, low, pr, user['full_name'])
                st.download_button("📄 Download My PDF Report", data=pdf, file_name=f"{user['full_name']}_Report.pdf", mime="application/pdf")
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        st.title(f"📝 Marks + Stats - {user.get('subject')}")
        learners=get_learners()
        c1,c2,c3,c4,c5=st.columns(5)
        with c1:
            lm={l['full_name']:l['id'] for l in learners}; sel=st.selectbox("Learner", list(lm.keys()) if lm else ["No learners"])
        with c2:
            subj=st.text_input("Subject", value=user.get('subject') if not is_admin else "Maths"); task_type=st.selectbox("Type", ["Test","Assignment","Exam","Project","Homework","Quiz"])
        with c3:
            task_name=st.text_input("Task Name", placeholder="Term 1 Test 1"); term=st.selectbox("Term",["Term 1","Term 2","Term 3","Term 4"])
        with c4:
            mark=st.number_input("Mark",0,100,50); total=st.number_input("Total",1,100,100)
        with c5:
            st.write("")
            if st.button("💾 Save Mark", type="primary"):
                pct=round(mark/total*100,1)
                supabase.table("school_marks").insert({"learner_id":lm[sel],"subject":subj,"term":term,"mark":pct,"task_type":task_type,"task_name":task_name,"total_marks":total}).execute()
                st.success("Saved!"); st.rerun()
        try:
            all_marks=supabase.table("school_marks").select("*").order("created_at",desc=True).execute().data
            if not is_admin: all_marks=[m for m in all_marks if m.get("subject")==user.get("subject")]
            if all_marks:
                df=pd.DataFrame(all_marks); name_map={l['id']:l['full_name'] for l in learners}; df['learner_name']=df['learner_id'].map(name_map).fillna("Learner")
                avg=df['mark'].mean(); high=df['mark'].max(); low=df['mark'].min(); pr=len(df[df['mark']>=40])/len(df)*100
                st.subheader("📊 Stats"); st.write(f"Avg: {avg:.1f}% | Highest: {high:.0f}% | Lowest: {low:.0f}% | Pass: {pr:.0f}%")
                st.bar_chart(df.groupby("task_type")["mark"].mean().reset_index(), x="task_type", y="mark")
                st.bar_chart(df.groupby("learner_name")["mark"].mean().reset_index(), x="learner_name", y="mark")
                st.dataframe(df[["learner_name","subject","term","task_type","task_name","mark"]], use_container_width=True)
                pdf=build_pdf(df, user.get('name',''), user.get('subject','All'), avg, high, low, pr, "Class")
                st.download_button("📄 Download FULL Class PDF", data=pdf, file_name=f"Marks_Report_{date.today()}.pdf", mime="application/pdf")
        except Exception as e: st.error(f"REAL ERROR: {e}")
elif menu in ["📚 Tasks", "📚 Give Task", "📚 My Tasks"]:
    if is_learner:
        st.title("📚 My Tasks - With Pictures & PDFs")
        try:
            tasks=supabase.table("school_tasks").select("*").eq("grade", user['grade']).order("created_at", desc=True).execute().data
            if not tasks: st.info("No tasks yet from your teacher.")
            for t in tasks:
                with st.expander(f"📚 {t['task_type']} - {t['task_name']} | Due: {t['due_date']} | {t['total_marks']} marks"):
                    st.write(f"**Subject:** {t['subject']} | **Teacher:** {t['teacher_name']}")
                    st.write(t['description'])
                    # --- SHOW PICTURE / PDF ATTACHMENT ---
                    if t.get('file_data') and t.get('file_name'):
                        st.write(f"📎 Attachment: **{t['file_name']}**")
                        try:
                            raw = base64.b64decode(t['file_data'])
                            if t.get('file_type','').startswith('image'):
                                st.image(raw, caption=t['file_name'], use_container_width=True)
                            elif 'pdf' in t.get('file_type','') or t['file_name'].lower().endswith('.pdf'):
                                st.download_button(f"📄 Download PDF - {t['file_name']}", data=raw, file_name=t['file_name'], mime="application/pdf", key=f"dl_pdf_{t['id']}")
                            else:
                                st.download_button(f"⬇️ Download {t['file_name']}", data=raw, file_name=t['file_name'], key=f"dl_other_{t['id']}")
                        except Exception as e: st.error(f"Could not open file: {e}")
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        st.title("📚 Give Task - With Picture / PDF")
        st.info("💡 You can attach a Picture (JPG/PNG) or PDF - Learners will see it and download it!")
        subj=st.text_input("Subject", value=user.get('subject','Maths') if not is_admin else "Maths")
        gr=st.selectbox("Grade to Send To", ["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
        tt=st.selectbox("Task Type", ["Assignment","Test","Project","Homework","Exam"])
        tn=st.text_input("Task Name"); desc=st.text_area("Instructions"); due=st.date_input("Due Date"); tot=st.number_input("Total Marks",1,100,100)
        uploaded = st.file_uploader("📎 Attach Picture or PDF (Optional)", type=["jpg","jpeg","png","pdf","docx"])
        if uploaded:
            st.success(f"Attached: {uploaded.name} - Learners will see it!")
            if uploaded.type.startswith("image"): st.image(uploaded, caption="Preview", use_container_width=True)
        if st.button("📩 Send Task to Learners", type="primary"):
            f_name=""; f_type=""; f_data=""
            if uploaded:
                f_name=uploaded.name; f_type=uploaded.type; f_data=base64.b64encode(uploaded.read()).decode()
            supabase.table("school_tasks").insert({"teacher_name": user.get('name'), "subject": subj, "grade": gr, "task_type": tt, "task_name": tn, "description": desc, "due_date": str(due), "total_marks": tot, "file_name": f_name, "file_type": f_type, "file_data": f_data}).execute()
            st.success(f"Task sent to {gr} with attachment!"); st.rerun()
        try:
            tasks=supabase.table("school_tasks").select("*").order("created_at",desc=True).execute().data
            if tasks:
                st.subheader("📋 All Sent Tasks")
                for t in tasks:
                    c1,c2 = st.columns([4,1])
                    c1.write(f"**{t['task_name']}** - {t['grade']} | 📎 {t.get('file_name','No file')}")
                    if c2.button("🗑️ Delete Task", key=f"del_task_{t['id']}"):
                        supabase.table("school_tasks").delete().eq("id", t['id']).execute(); st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu == "💰 Fees":
    st.title("💰 Fees"); learners=get_learners()
    if learners:
        lm={l['full_name']:l['id'] for l in learners}; sel=st.selectbox("Learner", list(lm.keys())); amt=st.number_input("Amount R",0.0,10000.0,500.0)
        if st.button("Record Payment"):
            supabase.table("school_fees").insert({"learner_id": lm[sel], "amount": amt, "method": "Cash", "status": "Paid"}).execute(); st.success("Paid!")

elif menu == "👩🏾‍🏫 Teachers":
    st.title("👩🏾‍🏫 Teachers - Admin Control")
    st.write("Only Administrator can add / fire teachers here.")
    if is_admin:
        n=st.text_input("Name"); un=st.text_input("Username"); pw=st.text_input("Password", type="password"); sub=st.selectbox("Subject",["Maths","English","Life Sciences","Geography","Physical Sciences","History"]); gr2=st.selectbox("Grade",["Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
        if st.button("➕ Add Teacher", type="primary"):
            supabase.table("teachers").insert({"name":n,"username":un,"password":pw,"subject":sub,"grade":gr2}).execute(); st.success(f"Added {n}!"); st.rerun()
    try:
        t=supabase.table("teachers").select("*").execute()
        if t.data:
            st.subheader("📋 All Teachers")
            for teacher in t.data:
                c1,c2,c3 = st.columns([3,1,1])
                c1.write(f"**{teacher['name']}** - {teacher.get('subject')} - {teacher.get('grade')} | Login: {teacher.get('username')}")
                if is_admin:
                    if c2.button("🔥 FIRE Teacher", key=f"fire_{teacher['id']}"):
                        supabase.table("teachers").delete().eq("id", teacher['id']).execute(); st.success(f"Fired {teacher['name']} - They can no longer login!"); st.rerun()
                    if c3.button("Reset Pass 1234", key=f"reset_t_{teacher['id']}"):
                        supabase.table("teachers").update({"password":"1234"}).eq("id", teacher['id']).execute(); st.success("Reset to 1234"); st.rerun()
        else: st.info("No teachers yet.")
    except Exception as e: st.error(f"REAL ERROR: {e}")
elif menu in ["📢 Post Moderation", "📢 My Posts", "📢 School Posts"]:
    st.title("📢 Posts")
    if is_learner:
        try:
            posts=supabase.table("school_posts").select("*").eq("status","Approved").order("created_at",desc=True).execute().data
            if not posts: st.info("No approved posts yet.")
            for p in posts:
                with st.expander(f"{p['title']} - {p['author']}"): st.write(p['content'])
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        title=st.text_input("Title"); cat=st.selectbox("Category",["Announcement","Event","Sports","Exam","General"]); content=st.text_area("Content")
        if st.button("Submit for Approval"):
            supabase.table("school_posts").insert({"author": user.get('name'), "title": title, "content": content, "category": cat, "status": "Pending"}).execute(); st.success("Submitted!"); st.rerun()
        try:
            posts=supabase.table("school_posts").select("*").order("created_at",desc=True).execute().data
            for p in posts:
                with st.expander(f"{p['title']} - {p['author']} [{p['status']}]"):
                    st.write(p['content'])
                    if is_admin and p['status']=="Pending":
                        c1,c2=st.columns(2)
                        if c1.button("✅ Approve", key=f"ap_{p['id']}"):
                            supabase.table("school_posts").update({"status":"Approved"}).eq("id",p['id']).execute(); st.rerun()
                        if c2.button("❌ Reject / Delete", key=f"rej_{p['id']}"):
                            supabase.table("school_posts").delete().eq("id",p['id']).execute(); st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")

if st.sidebar.button("Logout"):
    st.session_state.user=None; st.session_state.role=None; st.rerun()