import streamlit as st
import pandas as pd
from supabase import create_client
from datetime import date, timedelta
import io, base64, random, string
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

st.set_page_config(page_title="SchoolPro SA PRO - R3999/Year", page_icon="🏫", layout="wide")
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
if "user" not in st.session_state: st.session_state.user=None
if "role" not in st.session_state: st.session_state.role=None
if "school" not in st.session_state: st.session_state.school=None

SUPER_ADMIN_PASS = st.secrets.get("ADMIN_PASSWORD","Kagisoleonel.777")
CAPITEC_PAY_NUMBER = "1436442859"
PRICE = "R3999 per annum"

# ===== FIXED: FULL SA SUBJECTS LIST =====
SUBJECTS = ["Maths","English","Afrikaans","Siswati","isiZulu","isiXhosa","isiNdebele","Sepedi","Sesotho","Setswana","Xitsonga","Tshivenda","Natural Science","Social Science","Life Orientation","Technology","Creative Arts","EMS","History","Geography","Physical Sciences","Life Sciences","Accounting","Business Studies"]

def get_teacher_subjects(u):
    # Handles old single subject + new multi-subject "Maths, Siswati"
    s = u.get('subject','') if u else ''
    if not s: return []
    return [x.strip() for x in str(s).split(',') if x.strip()]

def SID():
    return str(st.session_state.school['id']) if st.session_state.school else ""
    # MAGIC LINK - Auto-unlock school from link ?key=SCH-XXXX
if not st.session_state.school and not st.session_state.user:
    try:
        qp = st.query_params
        magic_key = qp.get("key", "")
        if magic_key:
            r = supabase.table("school_licenses").select("*").eq("license_key", magic_key).execute()
            if r.data and r.data[0]['status'] == 'Approved':
                st.session_state.school = r.data[0]
                st.rerun()
    except Exception as e:
        pass

if not st.session_state.school and not st.session_state.user:
    st.title("🏫 SchoolPro SA PRO")
    st.subheader("The Complete School Management System - For South African Schools")
    t1, t2, t3 = st.tabs(["💰 Pay & Unlock Your School", "🔑 I Already Paid - Enter License Key", "👑 Super Admin (Owner Only)"])
    with t1:
        st.markdown(f"### 💰 Price: **{PRICE} per school**")
        st.info("1 school = 1 license = Unlimited Teachers + Learners + Parents for 1 year")
        st.markdown("### 📱 How To Pay - Capitec Pay")
        st.markdown(f"**1. Open Capitec App → Pay → Capitec Pay**\n**2. Send {PRICE} to:**")
        st.code(f"Capitec Pay Number: {CAPITEC_PAY_NUMBER}\nReference: YOUR SCHOOL NAME", language="text")
        s_name = st.text_input("School Name *", placeholder="e.g. Bushbuckridge Primary")
        c_name = st.text_input("Your Name (Principal / Admin) *")
        c_phone = st.text_input("WhatsApp Number *", placeholder="e.g. 082 123 4567")
        proof = st.text_input("Capitec Pay Reference / Proof *", placeholder="e.g. CAPITEC PAY REF 12345")
        if st.button("✅ I Paid - Register My School", type="primary"):
            if not s_name or not c_name or not c_phone: st.warning("Fill all fields")
            else:
                key = "SCH-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
                try:
                    supabase.table("school_licenses").insert({"school_name": s_name, "contact_name": c_name, "contact_phone": c_phone, "license_key": key, "status": "Pending"}).execute()
                    st.success(f"Registered! PENDING approval."); st.info(f"Your License Key will be: {key} - Tell Super Admin your school name: {s_name} and Ref: {proof}")
                except Exception as e: st.error(f"REAL ERROR: {e}")
    with t2:
        lk = st.text_input("License Key", placeholder="e.g. SCH-ABC123")
        if st.button("Unlock My School"):
            r = supabase.table("school_licenses").select("*").eq("license_key", lk).execute()
            if not r.data: st.error("Invalid key.")
            elif r.data[0]['status'] != 'Approved': st.error(f"Your school is still {r.data[0]['status']}.")
            else: st.session_state.school = r.data[0]; st.success(f"Unlocked! Welcome {r.data[0]['school_name']}"); st.rerun()
    with t3:
        pwd = st.text_input("Super Admin Password", type="password", key="super_pwd")
        if st.button("Login as Super Admin (Owner)"):
            if pwd == SUPER_ADMIN_PASS:
                st.session_state.user = {"name": "Super Admin (Owner)", "subject": "All", "grade": "All"}; st.session_state.role = "super_admin"; st.rerun()
            else: st.error("Wrong password")
    st.stop()

if st.session_state.role == "super_admin":
    st.title("👑 Super Admin - YOU OWN THIS APP")
    try:
        all_lic = supabase.table("school_licenses").select("*").order("created_at", desc=True).execute().data
        for lic in all_lic:
            c1,c2,c3,c4 = st.columns([3,1,1,1])
            c1.write(f"**{lic['school_name']}** - {lic['contact_name']} - {lic['contact_phone']} | Key: `{lic['license_key']}` | Admin Code: `{lic.get('admin_code','- NO CODE -')}` | Status: **{lic['status']}**")
            if lic['status'] == 'Pending':
                if c2.button("✅ Approve - Paid", key=f"ap_lic_{lic['id']}"):
                    exp = str(date.today() + timedelta(days=365))
                    new_admin_code = "ADMIN-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
                    supabase.table("school_licenses").update({"status":"Approved","expires_at":exp, "admin_code": new_admin_code}).eq("id", lic['id']).execute()
                    st.success(f"Approved {lic['school_name']}!"); st.info(f"Send: Key: {lic['license_key']} | Admin: {new_admin_code}"); st.rerun()
                if c3.button("❌ Reject", key=f"rej_lic_{lic['id']}"):
                    supabase.table("school_licenses").update({"status":"Rejected"}).eq("id", lic['id']).execute(); st.rerun()
            if c4.button("🗑️ Delete School", key=f"del_lic_{lic['id']}"):
                supabase.table("school_licenses").delete().eq("id", lic['id']).execute(); st.rerun()
    except Exception as e: st.error(f"REAL ERROR: {e}")
    if st.button("Logout Super Admin"):
        st.session_state.user=None; st.session_state.role=None; st.session_state.school=None; st.rerun()
    st.stop()
school_name = st.session_state.school['school_name'] if st.session_state.school else "School"

if not st.session_state.user:
    st.title(f"🏫 {school_name} - Login")
    st.success(f"✅ Licensed School - Paid {PRICE} - Expires: {st.session_state.school.get('expires_at','1 Year')}")
    t1,t2,t3 = st.tabs(["👩🏾‍🏫 Teacher","🛡️ Administrator","👩🏾‍🎓 Learner"])
    with t1:
        u=st.text_input("Teacher Username",key="tu"); p=st.text_input("Password",type="password",key="tp")
        if st.button("Login as Teacher"):
            r=supabase.table("teachers").select("*").eq("username",u).eq("password",p).eq("school_id",SID()).execute()
            if r.data: st.session_state.user=r.data[0]; st.session_state.role="teacher"; st.rerun()
            else: st.error("Wrong login")
    with t2:
        pwd=st.text_input("Administrator Password",type="password")
        if st.button("Login as Administrator"):
            school_admin_code = st.session_state.school.get('admin_code')
            if not school_admin_code: school_admin_code = st.secrets.get("ADMIN_PASSWORD","Kagisoleonel.777")
            if pwd==school_admin_code:
                st.session_state.user={"name":"Administrator","subject":"All","grade":"All"}; st.session_state.role="admin"; st.rerun()
            else: st.error("Wrong password")
    with t3:
        lu=st.text_input("Learner Username",key="lu"); lp=st.text_input("Learner Password",type="password",key="lp")
        if st.button("Login as Learner"):
            r=supabase.table("school_learners").select("*").eq("username",lu).eq("password",lp).eq("school_id",SID()).execute()
            if r.data: st.session_state.user=r.data[0]; st.session_state.role="learner"; st.rerun()
            else: st.error("Wrong learner login.")
    if st.button("🔒 Lock School - Back to Paywall"):
        st.session_state.school=None; st.rerun()
    st.stop()

user=st.session_state.user; role=st.session_state.role
is_admin=role=="admin"; is_teacher=role=="teacher"; is_learner=role=="learner"
st.sidebar.title(f"{school_name}"); st.sidebar.write(f"Hello, {user.get('name',user.get('full_name'))} 👋 - {role.upper()}")
if is_teacher:
    st.sidebar.caption(f"Subjects: {user.get('subject','')}")
if is_admin: menu=st.sidebar.radio("Admin Control:",["📊 Dashboard","👩🏾‍🎓 Learners","👤 Learner Profiling","✅ Attendance","📝 Marks + Stats + PDF","📚 Tasks","💰 Fees","👩🏾‍🏫 Teachers","📢 Post Moderation"])
elif is_teacher: menu=st.sidebar.radio("My Dashboard:",["📊 My Dashboard","👩🏾‍🎓 My Learners","👤 Learner Profiling","✅ Attendance","📝 Marks + Stats + PDF","📚 Give Task","📢 My Posts"])
else: menu=st.sidebar.radio("My Learning:",["📊 My Dashboard","📚 My Tasks","📝 My Marks + Report","📢 School Posts"])

def get_learners():
    try:
        q=supabase.table("school_learners").select("*").eq("school_id",SID()).order("created_at",desc=True)
        if is_teacher: q=q.eq("grade",user["grade"])
        return q.execute().data
    except Exception as e: st.error(f"REAL ERROR: {e}"); return []

def build_pdf(df, teacher_name, subject, avg, high, low, pass_rate, learner_name="All"):
    buffer=io.BytesIO(); doc=SimpleDocTemplate(buffer,pagesize=A4,topMargin=20*mm,bottomMargin=20*mm)
    styles=getSampleStyleSheet(); story=[]
    story.append(Paragraph(f"<b>{school_name} - Marks Report - {learner_name}</b>",styles['Title']))
    story.append(Paragraph(f"Teacher: {teacher_name} | Subject: {subject} | Date: {date.today()}",styles['Normal'])); story.append(Spacer(1,12))
    stats=[["Total","Average","Highest","Lowest","Pass Rate"],[str(len(df)),f"{avg:.1f}%",f"{high:.0f}%",f"{low:.0f}%",f"{pass_rate:.0f}%"]]
    tt=Table(stats,colWidths=[30*mm]*5); tt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e79')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(0,0),(-1,-1),'CENTER'),('GRID',(0,0),(-1,-1),0.5,colors.grey)]))
    story.append(tt); story.append(Spacer(1,12))
    rows=[["Learner","Subject","Term","Task Type","Task Name","Mark %"]]
    for _,r in df.iterrows(): rows.append([str(r.get('learner_name',''))[:20],str(r.get('subject','')),str(r.get('term','')),str(r.get('task_type','')),str(r.get('task_name',''))[:20],f"{r.get('mark',0):.0f}%"])
    t2=Table(rows,colWidths=[32*mm,22*mm,20*mm,25*mm,32*mm,20*mm],repeatRows=1); t2.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e79')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),0.5,colors.grey),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f2f2')])]))
    story.append(t2); doc.build(story); buffer.seek(0); return buffer

if menu in ["📊 Dashboard", "📊 My Dashboard"]:
    if is_learner:
        st.title(f"📊 Welcome, {user['full_name']} 👋 - {school_name}")
        try:
            mk = supabase.table("school_marks").select("*").eq("learner_id", user['id']).eq("school_id",SID()).execute().data
            at = supabase.table("school_attendance").select("*").eq("learner_id", user['id']).eq("school_id",SID()).execute().data
            c1,c2,c3=st.columns(3); avg=sum([m['mark'] for m in mk])/len(mk) if mk else 0
            c1.metric("My Average", f"{avg:.1f}%"); c2.metric("Total Tasks", len(mk))
            pres=len([a for a in at if a['status']=='Present']) if at else 0; c3.metric("Attendance", f"{pres}/{len(at)} Present" if at else "No record")
            if mk: st.bar_chart(pd.DataFrame(mk), x="task_type", y="mark"); st.dataframe(pd.DataFrame(mk), use_container_width=True)
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        st.title(f"📊 Dashboard - {user.get('name')} {'🛡️ ADMIN' if is_admin else ''} - {school_name}"); learners=get_learners(); st.metric("My Learners", len(learners))
        if learners: st.dataframe(pd.DataFrame(learners), use_container_width=True)

elif menu in ["👩🏾‍🎓 Learners", "👩🏾‍🎓 My Learners"]:
    st.title("👩🏾‍🎓 Learners - Add Login Too")
    fn=st.text_input("Full Name *"); gr=st.selectbox("Grade",["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"]); cn=st.text_input("Class",value="8A"); un=st.text_input("Learner Username *"); pw=st.text_input("Learner Password *"); pp=st.text_input("Parent Phone"); pn=st.text_input("Parent Name")
    if st.button("➕ Add Learner + Login", type="primary"):
        if not fn or not un or not pw: st.warning("Fill Name + Username + Password")
        else:
            try:
                supabase.table("school_learners").insert({"full_name":fn,"grade":gr,"class_name":cn,"username":un,"password":pw,"parent_phone":pp,"parent_name":pn,"school_id":SID()}).execute(); st.success(f"Added {fn}! Login: {un} / {pw}"); st.rerun()
            except Exception as e: st.error(f"REAL ERROR: {e}")
    st.divider(); data=get_learners()
    for l in data:
        c1,c2,c3=st.columns([3,1,1]); c1.write(f"**{l['full_name']}** - {l['grade']} | Login: {l.get('username','-')} / {l.get('password','-')}")
        if c2.button("🗑️ Delete", key=f"del_l_{l['id']}"): supabase.table("school_learners").delete().eq("id",l['id']).eq("school_id",SID()).execute(); st.rerun()

elif menu == "👤 Learner Profiling":
    st.title("👤 Learner Profiling"); learners=get_learners()
    if learners:
        m={f"{l['full_name']}":l for l in learners}; sel=st.selectbox("Select Learner", list(m.keys())); L=m[sel]
        st.write(f"**{L['full_name']} - {L['grade']}** | Login: {L.get('username','-')} / {L.get('password','-')}")
        if is_admin and st.button(f"🗑️ DELETE {L['full_name']} PERMANENTLY", type="primary"): supabase.table("school_learners").delete().eq("id",L['id']).eq("school_id",SID()).execute(); st.success("Deleted!"); st.rerun()
        try:
            mk=supabase.table("school_marks").select("*").eq("learner_id",L['id']).eq("school_id",SID()).execute().data
            if mk: df=pd.DataFrame(mk); st.bar_chart(df, x="task_type", y="mark"); st.dataframe(df, use_container_width=True)
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu == "✅ Attendance":
    st.title("✅ Attendance"); learners=get_learners(); d=st.date_input("Date", value=date.today())
    for l in learners:
        c1,c2=st.columns([3,1]); c1.write(l['full_name']); stt=c2.selectbox("Status",["Present","Absent","Late"], key=f"att_{l['id']}")
        if c2.button("Save", key=f"b_{l['id']}"): supabase.table("school_attendance").insert({"learner_id":l['id'],"date":str(d),"status":stt,"school_id":SID()}).execute(); st.success("Saved")

elif menu in ["📝 Marks + Stats + PDF", "📝 My Marks + Report"]:
    if is_learner:
        st.title("📝 My Marks + Report")
        try:
            mk=supabase.table("school_marks").select("*").eq("learner_id", user['id']).eq("school_id",SID()).execute().data
            if not mk: st.info("No marks yet.")
            else:
                df=pd.DataFrame(mk); df['learner_name']=user['full_name']; avg=df['mark'].mean(); high=df['mark'].max(); low=df['mark'].min(); pr=len(df[df['mark']>=40])/len(df)*100
                c1,c2,c3,c4=st.columns(4); c1.metric("Average",f"{avg:.1f}%"); c2.metric("Highest",f"{high:.0f}%"); c3.metric("Lowest",f"{low:.0f}%"); c4.metric("Pass Rate",f"{pr:.0f}%")
                st.bar_chart(df, x="task_type", y="mark"); st.dataframe(df, use_container_width=True)
                pdf=build_pdf(df,"Teacher","All",avg,high,low,pr,user['full_name']); st.download_button("📄 Download My PDF Report", data=pdf, file_name=f"{user['full_name']}_Report.pdf", mime="application/pdf")
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        # FIXED: Teacher now picks from HIS subjects list
        my_subjects = SUBJECTS if is_admin else get_teacher_subjects(user) or SUBJECTS
        st.title(f"📝 Marks + Stats - {', '.join(my_subjects) if not is_admin else 'All Subjects'}")
        learners=get_learners(); c1,c2,c3,c4,c5=st.columns(5)
        with c1: lm={l['full_name']:l['id'] for l in learners}; sel=st.selectbox("Learner", list(lm.keys()) if lm else ["No learners"])
        with c2: subj=st.selectbox("Subject", my_subjects); task_type=st.selectbox("Type",["Test","Assignment","Exam","Project","Homework","Quiz"])
        with c3: task_name=st.text_input("Task Name"); term=st.selectbox("Term",["Term 1","Term 2","Term 3","Term 4"])
        with c4: mark=st.number_input("Mark",0,100,50); total=st.number_input("Total",1,100,100)
        with c5:
            st.write("")
            if st.button("💾 Save Mark", type="primary"):
                pct=round(mark/total*100,1); supabase.table("school_marks").insert({"learner_id":lm[sel],"subject":subj,"term":term,"mark":pct,"task_type":task_type,"task_name":task_name,"total_marks":total,"school_id":SID()}).execute(); st.success("Saved!"); st.rerun()
        try:
            all_marks=supabase.table("school_marks").select("*").eq("school_id",SID()).order("created_at",desc=True).execute().data
            if not is_admin: all_marks=[m for m in all_marks if m.get("subject") in my_subjects]
            if all_marks:
                df=pd.DataFrame(all_marks); name_map={l['id']:l['full_name'] for l in learners}; df['learner_name']=df['learner_id'].map(name_map).fillna("Learner")
                avg=df['mark'].mean(); high=df['mark'].max(); low=df['mark'].min(); pr=len(df[df['mark']>=40])/len(df)*100
                st.subheader("📊 Stats"); st.write(f"Avg: {avg:.1f}% | Highest: {high:.0f}% | Lowest: {low:.0f}% | Pass: {pr:.0f}%")
                st.bar_chart(df.groupby("task_type")["mark"].mean().reset_index(), x="task_type", y="mark")
                st.dataframe(df[["learner_name","subject","term","task_type","task_name","mark"]], use_container_width=True)
                pdf=build_pdf(df,user.get('name',''),', '.join(my_subjects),avg,high,low,pr,"Class"); st.download_button("📄 Download FULL Class PDF", data=pdf, file_name=f"Marks_Report_{date.today()}.pdf", mime="application/pdf")
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu in ["📚 Tasks", "📚 Give Task", "📚 My Tasks"]:
    if is_learner:
        st.title("📚 My Tasks")
        try:
            tasks=supabase.table("school_tasks").select("*").eq("grade", user['grade']).eq("school_id",SID()).order("created_at", desc=True).execute().data
            if not tasks: st.info("No tasks yet.")
            for t in tasks:
                with st.expander(f"📚 {t['task_type']} - {t['task_name']} | Due: {t['due_date']}"):
                    st.write(f"**Subject:** {t['subject']} | **Teacher:** {t['teacher_name']}"); st.write(t['description'])
                    if t.get('file_data') and t.get('file_name'):
                        try:
                            raw=base64.b64decode(t['file_data'])
                            if t.get('file_type','').startswith('image'): st.image(raw, caption=t['file_name'], use_container_width=True)
                            else: st.download_button(f"⬇️ Download {t['file_name']}", data=raw, file_name=t['file_name'], key=f"dl_{t['id']}")
                        except Exception as e: st.error(f"Could not open file: {e}")
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        st.title("📚 Give Task - With Picture / PDF")
        my_subjects = SUBJECTS if is_admin else get_teacher_subjects(user) or SUBJECTS
        subj=st.selectbox("Subject", my_subjects); gr=st.selectbox("Grade to Send To",["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"]); tt=st.selectbox("Task Type",["Assignment","Test","Project","Homework","Exam"]); tn=st.text_input("Task Name"); desc=st.text_area("Instructions"); due=st.date_input("Due Date"); tot=st.number_input("Total Marks",1,100,100)
        uploaded=st.file_uploader("📎 Attach Picture or PDF (Optional)", type=["jpg","jpeg","png","pdf","docx"])
        if st.button("📩 Send Task to Learners", type="primary"):
            f_name=""; f_type=""; f_data=""
            if uploaded: f_name=uploaded.name; f_type=uploaded.type; f_data=base64.b64encode(uploaded.read()).decode()
            supabase.table("school_tasks").insert({"teacher_name":user.get('name'),"subject":subj,"grade":gr,"task_type":tt,"task_name":tn,"description":desc,"due_date":str(due),"total_marks":tot,"file_name":f_name,"file_type":f_type,"file_data":f_data,"school_id":SID()}).execute(); st.success(f"Task sent to {gr}!"); st.rerun()
        try:
            tasks=supabase.table("school_tasks").select("*").eq("school_id",SID()).order("created_at",desc=True).execute().data
            for t in tasks:
                c1,c2=st.columns([4,1]); c1.write(f"**{t['task_name']}** - {t['grade']} | 📎 {t.get('file_name','No file')}")
                if c2.button("🗑️ Delete Task", key=f"del_task_{t['id']}"): supabase.table("school_tasks").delete().eq("id",t['id']).eq("school_id",SID()).execute(); st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu == "💰 Fees":
    st.title("💰 Fees - Record Payment")
    learners=get_learners()
    if learners:
        lm={l['full_name']:l['id'] for l in learners}
        c1,c2,c3,c4 = st.columns(4)
        with c1: sel=st.selectbox("Learner", list(lm.keys()))
        with c2: amt=st.number_input("Amount R",0.0,10000.0,500.0)
        with c3: pay_type=st.selectbox("Payment Type / Method",["Cash","EFT / Bank Transfer","Card","Mobile Money","Debit Order"])
        with c4: pay_for=st.selectbox("What Is It For?",["School Fees / Tuition","Transport","Uniform","School Trip","Feeding Scheme","Stationery / Books","Registration","Other"])
        ref=st.text_input("Reference / Receipt No. (Optional)", placeholder="e.g. EFT REF 123 / Receipt 001")
        if st.button("💰 Record Payment", type="primary"):
            try:
                # method = payment type, status stores what it is for so old code still works
                supabase.table("school_fees").insert({"learner_id":lm[sel],"amount":amt,"method":pay_type,"status":f"Paid - {pay_for}","school_id":SID()}).execute()
                st.success(f"✅ {sel} paid R{amt:.2f} - {pay_type} - For {pay_for}")
                st.rerun()
            except Exception as e: st.error(f"REAL ERROR: {e}")
        st.divider()
        st.subheader("📜 Payment History")
        try:
            fees=supabase.table("school_fees").select("*").eq("school_id",SID()).order("created_at",desc=True).execute().data
            if fees:
                name_map={l['id']:l['full_name'] for l in learners}
                for f in fees:
                    st.write(f"**{name_map.get(f.get('learner_id'), 'Learner')}** - R{f.get('amount',0):.2f} - {f.get('method','Cash')} - {f.get('status','Paid')} - {str(f.get('created_at',''))[:10]}")
                total=sum([f.get('amount',0) for f in fees]); st.metric("Total Collected", f"R{total:.2f}")
            else: st.info("No payments yet.")
        except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu == "👩🏾‍🏫 Teachers":
    st.title("👩🏾‍🏫 Teachers - Admin Control")
    if is_admin:
        n=st.text_input("Name"); un=st.text_input("Username"); pw=st.text_input("Password", type="password")
        # FIXED: Multi-select, not 1 subject. Includes Siswati + Nguni
        subs=st.multiselect("Subjects Taught (Pick Many)", SUBJECTS, default=["Maths"])
        gr2=st.selectbox("Grade",["Grade R","Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6","Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12"])
        if st.button("➕ Add Teacher", type="primary"):
            if not subs: st.warning("Pick at least 1 subject")
            else:
                # Save as "Maths, Siswati" in same column - no DB change needed
                supabase.table("teachers").insert({"name":n,"username":un,"password":pw,"subject":", ".join(subs),"grade":gr2,"school_id":SID()}).execute(); st.success(f"Added {n} - {', '.join(subs)}!"); st.rerun()
    try:
        t=supabase.table("teachers").select("*").eq("school_id",SID()).execute()
        if t.data:
            for teacher in t.data:
                c1,c2=st.columns([3,1]); c1.write(f"**{teacher['name']}** - {teacher.get('subject')} - {teacher.get('grade')} | Login: {teacher.get('username')}")
                if is_admin and c2.button("🔥 FIRE Teacher", key=f"fire_{teacher['id']}"): supabase.table("teachers").delete().eq("id",teacher['id']).eq("school_id",SID()).execute(); st.rerun()
    except Exception as e: st.error(f"REAL ERROR: {e}")

elif menu in ["📢 Post Moderation", "📢 My Posts", "📢 School Posts"]:
    st.title("📢 Posts")
    if is_learner:
        try:
            posts=supabase.table("school_posts").select("*").eq("status","Approved").eq("school_id",SID()).order("created_at",desc=True).execute().data
            for p in posts:
                with st.expander(f"{p['title']} - {p['author']}"): st.write(p['content'])
        except Exception as e: st.error(f"REAL ERROR: {e}")
    else:
        title=st.text_input("Title"); cat=st.selectbox("Category",["Announcement","Event","Sports","Exam","General"]); content=st.text_area("Content")
        if st.button("Submit for Approval"): supabase.table("school_posts").insert({"author":user.get('name'),"title":title,"content":content,"category":cat,"status":"Pending","school_id":SID()}).execute(); st.success("Submitted!"); st.rerun()
        try:
            posts=supabase.table("school_posts").select("*").eq("school_id",SID()).order("created_at",desc=True).execute().data
            for p in posts:
                with st.expander(f"{p['title']} - {p['author']} [{p['status']}]"):
                    st.write(p['content'])
                    if is_admin and p['status']=="Pending":
                        if st.button("✅ Approve", key=f"ap_{p['id']}"): supabase.table("school_posts").update({"status":"Approved"}).eq("id",p['id']).eq("school_id",SID()).execute(); st.rerun()
        except Exception as e: st.error(f"REAL ERROR: {e}")

if st.sidebar.button("Logout"):
    st.session_state.user=None; st.session_state.role=None; st.rerun()
