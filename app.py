
import streamlit as st
import sqlite3, hashlib, secrets, json, csv, io
from datetime import datetime, date
import pandas as pd
import altair as alt

st.set_page_config(page_title="VoltWatch | Smart Energy", page_icon="⚡", layout="wide")
DB = "voltwatch.db"

def conn():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, username TEXT UNIQUE, email TEXT UNIQUE,
            salt TEXT, password_hash TEXT, full_name TEXT, avatar BLOB,
            theme TEXT DEFAULT 'Light', created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY, user_id INTEGER, created_at TEXT,
            daily_kwh REAL, monthly_kwh REAL, bill REAL, tariff REAL,
            details TEXT, FOREIGN KEY(user_id) REFERENCES users(id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS activity(
            id INTEGER PRIMARY KEY, user_id INTEGER, created_at TEXT,
            action TEXT, detail TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY, user_id INTEGER, created_at TEXT,
            message TEXT, read INTEGER DEFAULT 0)""")

def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 310000).hex()
    return salt, digest

def log(user_id, action, detail=""):
    with conn() as c:
        c.execute("INSERT INTO activity(user_id,created_at,action,detail) VALUES(?,?,?,?)",
                  (user_id, datetime.now().strftime("%Y-%m-%d %H:%M"), action, detail))

def notify(user_id, message):
    with conn() as c:
        c.execute("INSERT INTO notifications(user_id,created_at,message) VALUES(?,?,?)",
                  (user_id, datetime.now().strftime("%Y-%m-%d %H:%M"), message))

def current_user():
    with conn() as c:
        return c.execute("SELECT * FROM users WHERE id=?", (st.session_state.uid,)).fetchone()

init_db()
st.markdown("""
<style>
.block-container{padding-top:1.5rem;padding-bottom:2rem}
[data-testid="stSidebar"]{border-right:1px solid rgba(120,140,160,.18)}
.hero{padding:26px 28px;border-radius:18px;background:linear-gradient(115deg,#123b58,#087e83);color:white;margin-bottom:18px}
.hero h1{color:white;margin:0;font-size:2rem}.hero p{color:#d9f3f0;margin:.4rem 0 0}
.smallmuted{color:#718096;font-size:.88rem}
div[data-testid="stMetric"]{background:rgba(20,130,140,.07);padding:14px;border-radius:14px}
</style>
""", unsafe_allow_html=True)

if "uid" not in st.session_state: st.session_state.uid = None
if "page" not in st.session_state: st.session_state.page = "Home"

def auth_screen():
    st.markdown('<div class="hero"><h1>⚡ VoltWatch</h1><p>Monitor smart. Understand energy. Make informed choices.</p></div>', unsafe_allow_html=True)
    left, right = st.columns([1.1,1])
    with left:
        st.subheader("Welcome to smarter energy tracking")
        st.write("Estimate appliance-wise electricity use, review your reports and understand your household energy patterns.")
        st.info("This is a learning prototype. It does not connect to a real electricity meter.")
    with right:
        tab1, tab2 = st.tabs(["Sign in", "Create account"])
        with tab1:
            login_id = st.text_input("Username or email", key="login_id")
            login_pw = st.text_input("Password", type="password", key="login_pw")
            if st.button("Sign in", use_container_width=True, type="primary"):
                with conn() as c:
                    u = c.execute("SELECT * FROM users WHERE username=? OR email=?", (login_id.strip(), login_id.strip().lower())).fetchone()
                if u:
                    _, digest = hash_pw(login_pw, u["salt"])
                    if secrets.compare_digest(digest, u["password_hash"]):
                        st.session_state.uid = u["id"]; st.session_state.page = "Home"
                        log(u["id"], "Signed in")
                        st.rerun()
                st.error("Login details not recognized.")
        with tab2:
            name = st.text_input("Full name", key="reg_name")
            username = st.text_input("Username", key="reg_user")
            email = st.text_input("Email", key="reg_email")
            pw1 = st.text_input("Create password", type="password", key="reg_pw1")
            pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
            if st.button("Create account", use_container_width=True, type="primary"):
                if not all([name.strip(), username.strip(), email.strip(), pw1]): st.warning("Please complete all fields.")
                elif "@" not in email or "." not in email: st.warning("Enter a valid email address.")
                elif len(pw1) < 8: st.warning("Use a password with at least 8 characters.")
                elif pw1 != pw2: st.warning("Passwords do not match.")
                else:
                    salt, digest = hash_pw(pw1)
                    try:
                        with conn() as c:
                            c.execute("INSERT INTO users(username,email,salt,password_hash,full_name,created_at) VALUES(?,?,?,?,?,?)",
                                      (username.strip(), email.strip().lower(), salt, digest, name.strip(), date.today().isoformat()))
                            uid = c.execute("SELECT id FROM users WHERE username=?", (username.strip(),)).fetchone()["id"]
                        st.session_state.uid=uid; st.session_state.page="Home"
                        log(uid,"Account created"); notify(uid,"Welcome to VoltWatch! Add appliance details to create your first estimate.")
                        st.success("Account created."); st.rerun()
                    except sqlite3.IntegrityError: st.error("That username or email is already registered.")
    st.caption("Prototype security note: use a unique password. This classroom app does not include email verification, password reset, HTTPS deployment or production-grade account controls.")

if st.session_state.uid is None:
    auth_screen()
    st.stop()

u = current_user()
pages = ["Home","Calculate Usage","Dashboard","Analytics","My Reports","Notifications","Activity History","My Profile","Settings","Help & Support","About Project"]
with st.sidebar:
    st.markdown("## ⚡ VoltWatch")
    st.caption("Smart electricity companion")
    avatar = u["avatar"]
    if avatar:
        st.image(bytes(avatar), width=86)
    else:
        st.markdown(f"### 👤 {u['full_name']}")
    st.caption(u["email"])
    st.divider()
    for p in pages:
        if st.button(("● " if st.session_state.page==p else "")+p, key="nav_"+p, use_container_width=True):
            st.session_state.page=p; st.rerun()
    st.divider()
    if st.button("Log out", use_container_width=True):
        log(u["id"],"Signed out")
        st.session_state.uid=None; st.session_state.page="Home"; st.rerun()

def reports_df():
    with conn() as c:
        rows=c.execute("SELECT * FROM reports WHERE user_id=? ORDER BY id DESC",(u["id"],)).fetchall()
    return pd.DataFrame([dict(r) for r in rows])

def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

page=st.session_state.page
if page=="Home":
    hero(f"Hello, {u['full_name'].split()[0]} 👋","Welcome back. Here's your personal energy workspace.")
    df=reports_df()
    if len(df):
        latest=df.iloc[0]
        a,b,c,d=st.columns(4)
        a.metric("Latest daily usage",f"{latest.daily_kwh:.2f} kWh")
        b.metric("Monthly estimate",f"{latest.monthly_kwh:.1f} kWh")
        c.metric("Estimated bill",f"₹{latest.bill:,.0f}")
        c2 = len(df)
        d.metric("Saved reports",str(c2))
    else:
        st.info("Your dashboard is ready. Add appliance details to see your first electricity estimate.")
        a,b,c=st.columns(3); a.metric("Daily usage","--"); b.metric("Monthly estimate","--"); c.metric("Estimated bill","--")
    x,y=st.columns([1.35,1])
    with x:
        st.subheader("Quick actions")
        q1,q2=st.columns(2)
        if q1.button("➕ Calculate usage",use_container_width=True,type="primary"): st.session_state.page="Calculate Usage"; st.rerun()
        if q2.button("📄 View my reports",use_container_width=True): st.session_state.page="My Reports"; st.rerun()
        st.subheader("Recent activity")
        with conn() as c:
            acts=c.execute("SELECT * FROM activity WHERE user_id=? ORDER BY id DESC LIMIT 5",(u["id"],)).fetchall()
        if acts:
            for a in acts: st.write(f"**{a['action']}** · {a['created_at']}  \n{a['detail']}")
        else: st.caption("Your recent actions will appear here.")
    with y:
        st.subheader("Energy tips")
        st.success("Switch off appliances when they are not needed.")
        st.info("Compare estimated usage across reports to spot changes.")
        st.warning("Use appliance wattage and hours as estimates; actual usage may differ.")
    st.caption("VoltWatch • Personal energy monitoring prototype")

elif page=="Calculate Usage":
    hero("Calculate electricity usage","Enter appliance details to estimate your daily and monthly consumption.")
    with st.form("calc_form"):
        tariff=st.number_input("Electricity tariff (₹ per kWh)",min_value=0.0,value=8.0,step=.5)
        budget=st.number_input("Monthly budget (₹, optional)",min_value=0.0,value=0.0,step=100.0)
        st.markdown("#### Appliances")
        appliances=[]
        defaults=[("Fan",75,2,8),("LED bulb",9,4,6),("Television",100,1,4),("Refrigerator",180,1,10),("Laptop",65,1,5)]
        for i,(nm,w,q,h) in enumerate(defaults):
            st.markdown(f"**{nm}**")
            aa,bb,cc=st.columns(3)
            watts=aa.number_input("Power (W)",0,5000,w,key=f"w{i}")
            qty=bb.number_input("Quantity",0,30,q,key=f"q{i}")
            hours=cc.number_input("Hours/day",0.0,24.0,float(h),.5,key=f"h{i}")
            appliances.append({"Appliance":nm,"Power (W)":watts,"Quantity":qty,"Hours/day":hours})
        extra=st.text_input("Additional appliance name (optional)")
        if extra:
            ea,eb,ec=st.columns(3)
            ew=ea.number_input("Extra power (W)",0,5000,100,key="ew")
            eq=eb.number_input("Extra quantity",0,30,1,key="eq")
            eh=ec.number_input("Extra hours/day",0.0,24.0,1.0,.5,key="eh")
            appliances.append({"Appliance":extra,"Power (W)":ew,"Quantity":eq,"Hours/day":eh})
        submitted=st.form_submit_button("Calculate and save report",type="primary",use_container_width=True)
    if submitted:
        rows=[]
        for a in appliances:
            kwh=a["Power (W)"]*a["Quantity"]*a["Hours/day"]/1000
            rows.append({**a,"Daily kWh":kwh})
        detail=pd.DataFrame(rows)
        daily=float(detail["Daily kWh"].sum()); monthly=daily*30; bill=monthly*tariff
        with conn() as c:
            c.execute("INSERT INTO reports(user_id,created_at,daily_kwh,monthly_kwh,bill,tariff,details) VALUES(?,?,?,?,?,?,?)",
                      (u["id"],datetime.now().strftime("%Y-%m-%d %H:%M"),daily,monthly,bill,tariff,detail.to_json(orient="records")))
        log(u["id"],"Calculated usage",f"{daily:.2f} kWh/day")
        notify(u["id"],f"New estimate saved. Estimated monthly bill: ₹{bill:,.0f}.")
        if budget>0 and bill>budget: notify(u["id"],f"Budget alert: estimated bill ₹{bill:,.0f} is above your ₹{budget:,.0f} budget.")
        st.success("Your estimate has been saved!")
        aa,bb,cc=st.columns(3); aa.metric("Daily usage",f"{daily:.2f} kWh"); bb.metric("Monthly usage",f"{monthly:.1f} kWh"); cc.metric("Estimated bill",f"₹{bill:,.0f}")
        st.dataframe(detail,use_container_width=True,hide_index=True)
        st.session_state.last_calc=detail

elif page=="Dashboard":
    hero("Your energy dashboard","A clear snapshot of your saved electricity estimates.")
    df=reports_df()
    if df.empty: st.info("No reports yet. Go to Calculate Usage to create one.")
    else:
        latest=df.iloc[0]
        a,b,c,d=st.columns(4)
        a.metric("Daily usage",f"{latest.daily_kwh:.2f} kWh"); b.metric("Monthly usage",f"{latest.monthly_kwh:.1f} kWh")
        c.metric("Estimated bill",f"₹{latest.bill:,.0f}"); d.metric("Reports",len(df))
        chart=df.sort_values("id")
        st.subheader("Monthly bill trend")
        st.line_chart(chart.set_index("created_at")[["bill"]],use_container_width=True)
        st.subheader("Latest appliance breakdown")
        details=pd.DataFrame(json.loads(latest.details))
        if not details.empty:
            st.bar_chart(details.set_index("Appliance")[["Daily kWh"]],use_container_width=True)
            st.dataframe(details,use_container_width=True,hide_index=True)

elif page=="Analytics":
    hero("Energy analytics","Explore how your saved estimates change over time.")
    df=reports_df()
    if df.empty: st.info("Save at least one calculation to unlock analytics.")
    else:
        df=df.sort_values("id")
        metric=st.selectbox("Choose metric",["daily_kwh","monthly_kwh","bill"],format_func=lambda x:{"daily_kwh":"Daily consumption (kWh)","monthly_kwh":"Monthly consumption (kWh)","bill":"Estimated bill (₹)"}[x])
        st.area_chart(df.set_index("created_at")[[metric]],use_container_width=True)
        st.dataframe(df[["created_at","daily_kwh","monthly_kwh","bill"]],use_container_width=True,hide_index=True)

elif page=="My Reports":
    hero("My reports","Your saved calculations, ready to review and download.")
    df=reports_df()
    if df.empty: st.info("No saved reports yet.")
    else:
        st.dataframe(df[["created_at","daily_kwh","monthly_kwh","bill","tariff"]],use_container_width=True,hide_index=True)
        st.download_button("⬇ Download all reports (CSV)",df.to_csv(index=False).encode("utf-8"),"voltwatch_reports.csv","text/csv",use_container_width=True)
        opts={f"Report #{r.id} · {r.created_at}":int(r.id) for r in df.itertuples()}
        selected=st.selectbox("View report details",list(opts))
        r=df[df.id==opts[selected]].iloc[0]
        st.write(f"**Daily:** {r.daily_kwh:.2f} kWh · **Monthly:** {r.monthly_kwh:.1f} kWh · **Estimated bill:** ₹{r.bill:,.2f}")
        st.dataframe(pd.DataFrame(json.loads(r.details)),use_container_width=True,hide_index=True)

elif page=="Notifications":
    hero("Notifications","Usage alerts and updates from your VoltWatch account.")
    with conn() as c:
        ns=c.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC",(u["id"],)).fetchall()
    if not ns: st.info("You're all caught up. No notifications yet.")
    for n in ns:
        with st.container(border=True):
            st.write(n["message"]); st.caption(n["created_at"])
            if not n["read"]:
                if st.button("Mark as read",key=f"read{n['id']}"):
                    with conn() as c: c.execute("UPDATE notifications SET read=1 WHERE id=?",(n["id"],))
                    st.rerun()

elif page=="Activity History":
    hero("Activity history","A record of recent actions in your account.")
    with conn() as c: acts=c.execute("SELECT created_at,action,detail FROM activity WHERE user_id=? ORDER BY id DESC LIMIT 100",(u["id"],)).fetchall()
    if acts: st.dataframe(pd.DataFrame([dict(a) for a in acts]),use_container_width=True,hide_index=True)
    else: st.info("No activity recorded yet.")

elif page=="My Profile":
    hero("My profile","Manage your personal account information.")
    with st.form("profile_form"):
        st.text_input("Username",value=u["username"],disabled=True)
        fullname=st.text_input("Full name",value=u["full_name"])
        email=st.text_input("Email address",value=u["email"])
        photo=st.file_uploader("Upload profile picture",type=["png","jpg","jpeg"])
        submitted=st.form_submit_button("Save profile",type="primary")
    if submitted:
        if not fullname.strip() or "@" not in email: st.error("Enter a name and valid email.")
        else:
            try:
                with conn() as c:
                    if photo: c.execute("UPDATE users SET full_name=?,email=?,avatar=? WHERE id=?",(fullname.strip(),email.strip().lower(),photo.getvalue(),u["id"]))
                    else: c.execute("UPDATE users SET full_name=?,email=? WHERE id=?",(fullname.strip(),email.strip().lower(),u["id"]))
                log(u["id"],"Updated profile"); st.success("Profile updated."); st.rerun()
            except sqlite3.IntegrityError: st.error("That email is already used by another account.")
    st.caption(f"Member since: {u['created_at']}")

elif page=="Settings":
    hero("Settings","Choose how VoltWatch looks and manage your account preferences.")
    theme=st.selectbox("Appearance",["Light","Dark"],index=0 if u["theme"]=="Light" else 1)
    if st.button("Save appearance preference"):
        with conn() as c: c.execute("UPDATE users SET theme=? WHERE id=?",(theme,u["id"]))
        log(u["id"],"Changed appearance preference",theme); st.success("Preference saved. Restart or refresh the app to apply your preferred browser theme.")
    st.subheader("Account security")
    with st.form("pw_form"):
        old=st.text_input("Current password",type="password")
        new=st.text_input("New password (at least 8 characters)",type="password")
        confirm=st.text_input("Confirm new password",type="password")
        change=st.form_submit_button("Update password")
    if change:
        _,oldhash=hash_pw(old,u["salt"])
        if not secrets.compare_digest(oldhash,u["password_hash"]): st.error("Current password is incorrect.")
        elif len(new)<8: st.error("New password must be at least 8 characters.")
        elif new!=confirm: st.error("Passwords do not match.")
        else:
            salt,digest=hash_pw(new)
            with conn() as c: c.execute("UPDATE users SET salt=?,password_hash=? WHERE id=?",(salt,digest,u["id"]))
            log(u["id"],"Changed password"); st.success("Password updated.")

elif page=="Help & Support":
    hero("Help & support","Quick guidance for using your energy dashboard.")
    with st.expander("How is electricity usage calculated?"):
        st.write("Daily kWh = appliance watts × quantity × hours used per day ÷ 1,000. Monthly usage is estimated as daily usage × 30.")
    with st.expander("Is this connected to my real electricity meter?"):
        st.write("No. This version uses values entered by the user. It does not collect live meter readings.")
    with st.expander("Why can my actual bill be different?"):
        st.write("The estimate uses a flat tariff and does not include slab rates, fixed charges, taxes or other utility-specific adjustments.")
    with st.expander("How do I download reports?"):
        st.write("Open My Reports and use the CSV download button.")
    st.text_area("Feedback or question",key="feedback",placeholder="Write your feedback here...")
    if st.button("Save feedback"):
        if st.session_state.get("feedback","").strip():
            log(u["id"],"Submitted feedback",st.session_state.feedback.strip()); st.success("Thank you. Your feedback has been added to your activity history.")
        else: st.warning("Please enter feedback first.")

elif page=="About Project":
    hero("About VoltWatch","A student-built smart electricity usage estimation and monitoring prototype.")
    st.markdown("### Project objective")
    st.write("Help users estimate appliance-wise energy consumption, understand estimated bills and review historical calculations.")
    st.markdown("### Technology stack")
    st.write("Python • Streamlit • SQLite • Pandas • Altair")
    st.markdown("### Important limitations")
    st.warning("This prototype does not connect to a live smart meter. Appliance usage is estimated from user-entered rated power and hours. Bill estimates use a flat tariff. Forecasting and real-time AI anomaly detection are not included in this version.")
    st.markdown("### Project credits")
    st.write("VoltWatch — Smart Electricity Consumption Dashboard")
    st.caption("Version 2.0 • Educational prototype")
