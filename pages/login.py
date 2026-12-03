import secrets
import streamlit as st
from html import escape
from services.auth_service import (
    authenticate_user,
    authenticate_with_otp,
    complete_registration_with_otp,
    get_resend_cooldown_remaining,
    request_otp,
    reset_password_with_token,
    start_registration_with_otp,
    validate_password_strength,
    verify_password_reset_otp,
)
from database.db_manager import get_connection

if "auth_client_ctx" not in st.session_state:
    st.session_state["auth_client_ctx"] = secrets.token_hex(8)
if "signin_view" not in st.session_state:
    st.session_state["signin_view"] = "password"  # password | otp | forgot
if "otp_login_stage" not in st.session_state:
    st.session_state["otp_login_stage"] = "request"
if "fp_stage" not in st.session_state:
    st.session_state["fp_stage"] = "request"
if "reg_stage" not in st.session_state:
    st.session_state["reg_stage"] = "form"

# ── Load global stylesheet ─────────────────────────────────────────
with open("assets/style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Page-scoped Sunset Glassmorphism Styles ────────────────────────
st.markdown("""<style>
/* Hide sidebar on auth pages */
section[data-testid="stSidebar"] { display: none !important; }
[data-testid="collapsedControl"]  { display: none !important; }

.block-container {
    max-width: 1200px !important;
    padding-top: 1rem !important;
    padding-bottom: 2rem !important;
}

/* ── Animated page entrance ── */
.block-container {
    animation: page-slide-in 0.55s cubic-bezier(0.22,1,0.36,1) both;
}
@keyframes page-slide-in {
    from { opacity:0; transform:translateY(22px); }
    to   { opacity:1; transform:translateY(0); }
}

/* ── Top brand bar ── */
.auth-header-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: rgba(16,24,43,0.72);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px;
    padding: 12px 24px;
    margin-bottom: 24px;
    backdrop-filter: blur(16px);
    box-shadow: 0 4px 24px rgba(0,0,0,0.28);
    animation: fade-down 0.5s ease both;
}
@keyframes fade-down {
    from { opacity:0; transform:translateY(-14px); }
    to   { opacity:1; transform:translateY(0); }
}
.auth-brand-logo {
    font-size: 1.9rem; display:inline-block;
    animation: orb-float 3s ease-in-out infinite;
}
@keyframes orb-float { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-6px)} }
.auth-brand-name {
    font-family:'Outfit',sans-serif !important;
    font-size:1.28rem !important; font-weight:900 !important;
    color:#fff !important; margin:0 !important; line-height:1.1; letter-spacing:0.3px;
}
.auth-brand-sub {
    font-size:0.70rem !important; font-weight:700; letter-spacing:0.09em;
    text-transform:uppercase; color:rgba(255,122,89,0.9) !important; margin:0 !important;
}
.auth-badges { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
.auth-pill {
    display:inline-flex; align-items:center; gap:6px;
    padding:5px 13px; border-radius:999px;
    font-size:0.74rem; font-weight:700; color:#E2E8F0;
    background:rgba(255,255,255,0.08); border:1px solid rgba(255,255,255,0.14);
}
.live-dot {
    width:8px; height:8px; border-radius:50%;
    background:#10B981; box-shadow:0 0 10px #10B981; display:inline-block;
    animation: pulse-dot 1.6s ease-in-out infinite;
}
@keyframes pulse-dot { 0%,100%{opacity:1} 50%{opacity:0.4} }

/* ── Hero box ── */
.hero-box {
    background: linear-gradient(155deg,rgba(16,24,43,0.95) 0%,rgba(23,36,61,0.90) 55%,rgba(47,78,115,0.84) 100%);
    border: 1px solid rgba(255,255,255,0.15);
    border-radius: 24px;
    padding: 36px 32px;
    min-height: 580px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
    backdrop-filter: blur(20px);
    box-shadow: 0 20px 56px rgba(10,16,30,0.5);
    animation: slide-right 0.6s cubic-bezier(0.22,1,0.36,1) 0.1s both;
}
@keyframes slide-right {
    from { opacity:0; transform:translateX(-28px); }
    to   { opacity:1; transform:translateX(0); }
}
.hero-box::before {
    content:''; position:absolute; inset:0;
    background:
      radial-gradient(ellipse at 85% 15%,rgba(255,122,89,0.24) 0%,transparent 50%),
      radial-gradient(ellipse at 15% 85%,rgba(63,111,159,0.32) 0%,transparent 55%);
    pointer-events:none;
}
.hero-tag {
    display:inline-flex; align-items:center; gap:6px;
    background:rgba(255,122,89,0.16); border:1px solid rgba(255,122,89,0.38);
    padding:4px 13px; border-radius:999px;
    font-size:0.74rem; font-weight:700; color:#FFB07C !important;
    letter-spacing:0.06em; text-transform:uppercase;
    margin-bottom:14px; position:relative; z-index:1;
}
.hero-h2 {
    font-family:'Outfit',sans-serif !important;
    font-size:2.4rem !important; font-weight:900 !important;
    color:#fff !important; line-height:1.17 !important;
    margin:0 0 14px 0 !important; position:relative; z-index:1;
}
.hero-accent {
    background:linear-gradient(135deg,#FF7A59 0%,#FFB07C 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; display:inline;
}
.hero-desc {
    color:rgba(255,255,255,0.84) !important; font-size:0.95rem !important;
    line-height:1.68 !important; max-width:430px;
    margin:0 0 26px 0 !important; position:relative; z-index:1;
}

/* ── Feature rows ── */
.feat-grid {
    display:flex; flex-direction:column; gap:10px;
    position:relative; z-index:1; margin-bottom:20px;
}
.feat-row {
    display:flex; align-items:center; gap:14px;
    padding:10px 14px;
    background:rgba(255,255,255,0.055);
    border:1px solid rgba(255,255,255,0.10);
    border-radius:12px; transition:all 0.28s ease;
}
.feat-row:hover {
    background:rgba(255,255,255,0.10);
    border-color:rgba(255,122,89,0.38); transform:translateX(5px);
}
.feat-icon {
    width:40px; height:40px; flex-shrink:0;
    background:linear-gradient(135deg,rgba(255,122,89,0.26) 0%,rgba(255,107,107,0.18) 100%);
    border:1px solid rgba(255,122,89,0.38); border-radius:10px;
    display:flex; align-items:center; justify-content:center; font-size:1.15rem;
}
.feat-title { display:block; color:#fff !important; font-size:0.88rem !important; font-weight:700 !important; }
.feat-sub   { color:rgba(255,255,255,0.65) !important; font-size:0.76rem !important; }

/* ── Trust bar ── */
.trust-bar {
    display:flex; align-items:center; justify-content:space-between;
    padding-top:16px; border-top:1px solid rgba(255,255,255,0.13);
    position:relative; z-index:1;
}
.trust-item { display:flex; flex-direction:column; align-items:center; }
.trust-num { font-family:'Outfit',sans-serif; font-size:1.2rem; font-weight:900; color:#FFB07C; }
.trust-lbl { font-size:0.68rem; color:rgba(255,255,255,0.58); text-transform:uppercase; letter-spacing:0.06em; }

/* ── Right form column glass styling ── */
.right-form-col {
    animation: slide-left 0.6s cubic-bezier(0.22,1,0.36,1) 0.15s both;
}
@keyframes slide-left {
    from { opacity:0; transform:translateX(28px); }
    to   { opacity:1; transform:translateX(0); }
}

/* ── Auth Card Tabs styling ── */
div[data-testid="stTabs"] {
    background: linear-gradient(155deg, rgba(16,24,43,0.95) 0%, rgba(23,36,61,0.90) 55%, rgba(47,78,115,0.84) 100%) !important;
    border: 1px solid rgba(255,255,255,0.18) !important;
    border-radius: 24px !important;
    padding: 24px 28px !important;
    backdrop-filter: blur(20px) !important;
    box-shadow: 0 20px 56px rgba(10,16,30,0.45) !important;
    min-height: 580px !important;
    animation: slide-left 0.6s cubic-bezier(0.22,1,0.36,1) 0.15s both;
}
div[data-testid="stTabs"]:hover {
    border-color: rgba(255,122,89,0.35) !important;
    transition: border-color 0.3s ease;
}

/* Tab bar header */
div[data-testid="stTabs"] > div:first-child {
    border-bottom: 1px solid rgba(255,255,255,0.12) !important;
    margin-bottom: 20px !important;
    gap: 8px !important;
}

/* Streamlit tabs styling for auth */
div[data-testid="stTabs"] button[data-testid="stTab"] {
    font-size: 0.95rem !important;
    font-weight: 700 !important;
    color: rgba(255,255,255,0.65) !important;
    padding: 10px 20px !important;
    border-radius: 10px 10px 0 0 !important;
    transition: all 0.25s ease !important;
    border: none !important;
}
div[data-testid="stTabs"] button[data-testid="stTab"][aria-selected="true"] {
    color: #FFB07C !important;
    border-bottom: 3px solid #FF7A59 !important;
    background: rgba(255,122,89,0.10) !important;
}
[data-testid="stTabs"] [data-testid="stTabContent"] {
    animation: tab-fade 0.3s ease both;
}
@keyframes tab-fade {
    from { opacity:0; transform:translateY(8px); }
    to   { opacity:1; transform:translateY(0); }
}

/* Card title / sub inside tabs */
.card-title {
    font-family:'Outfit',sans-serif !important;
    font-size:1.75rem !important; font-weight:900 !important;
    color:#fff !important; margin:0 0 4px 0 !important; letter-spacing:-0.2px;
}
.card-sub {
    color:rgba(255,255,255,0.74) !important; font-size:0.88rem !important;
    margin:0 0 16px 0 !important; line-height:1.5;
}

/* Input labels — crisp white on dark card (inputs themselves styled globally in style.css) */
div[data-testid="stTextInput"] label,
div[data-testid="stCheckbox"] label span {
    color: rgba(255,255,255,0.82) !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
}

/* Primary button — sunset gradient */
div[data-testid="stFormSubmitButton"] > button[kind="primary"],
button[kind="primary"] {
    background: linear-gradient(135deg, #FF7A59 0%, #FF6B6B 100%) !important;
    border: none !important;
    border-radius: 12px !important;
    color: #fff !important;
    font-weight: 800 !important;
    font-size: 0.96rem !important;
    padding: 12px 20px !important;
    letter-spacing: 0.03em !important;
    box-shadow: 0 6px 20px rgba(255,107,107,0.38) !important;
    transition: all 0.25s ease !important;
}
div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
button[kind="primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 10px 28px rgba(255,107,107,0.52) !important;
    filter: brightness(1.08) !important;
}

/* Demo box */
.demo-box {
    margin-top:16px; padding:13px 15px; border-radius:12px;
    background:rgba(255,122,89,0.08); border:1px dashed rgba(255,122,89,0.38);
}
.demo-lbl { font-size:0.74rem; color:#FFB07C; font-weight:700; text-transform:uppercase; letter-spacing:0.07em; }
.demo-txt { font-size:0.78rem; color:rgba(255,255,255,0.68); margin:4px 0 0 0; }

/* Secure footer */
.sec-foot {
    display:flex; align-items:center; justify-content:center; gap:7px;
    margin-top:14px; font-size:0.73rem; color:rgba(255,255,255,0.46); text-align:center;
}

/* Perks list */
.perks-box {
    margin-top:12px; padding:12px 14px;
    background:rgba(255,255,255,0.05); border-radius:10px;
    font-size:0.76rem; color:rgba(255,255,255,0.72);
}
</style>""", unsafe_allow_html=True)

# ── Top Brand Bar ──────────────────────────────────────────────────
st.markdown("""
<div class="auth-header-bar">
<div style="display:flex;align-items:center;gap:12px;">
<span class="auth-brand-logo">🌍</span>
<div>
<p class="auth-brand-name">SmartTravel AI</p>
<p class="auth-brand-sub">Next-Gen Indian Explorer &amp; Highway Radar</p>
</div>
</div>
<div class="auth-badges">
<span class="auth-pill"><span class="live-dot"></span> AI Services Live</span>
<span class="auth-pill">🔒 AES-256 Encrypted</span>
<span class="auth-pill">🇮🇳 30+ Indian Cities</span>
</div>
</div>
""", unsafe_allow_html=True)

# ── Two-column layout ──────────────────────────────────────────────
col_hero, col_form = st.columns([1.1, 1], gap="large")

# ══════════════════════ LEFT HERO COLUMN ══════════════════════════
with col_hero:
    st.markdown("""
<div class="hero-box">
<div>
<div class="hero-tag">✨ Travel Intelligence Platform</div>
<h2 class="hero-h2">Plan Smarter.<br><span class="hero-accent">Travel Safer.</span><br>Explore India In Full Color.</h2>
<p class="hero-desc">Your end-to-end intelligent itinerary planner with real-time weather, official highway blackspot safety alerts, and exact GPS coordinates for 30+ major Indian destinations.</p>
</div>
<div>
<div class="feat-grid">
<div class="feat-row">
<div class="feat-icon">🧭</div>
<div><span class="feat-title">AI Day-by-Day Itineraries</span><span class="feat-sub">Tailored daily flow matching your style, pace, and budget</span></div>
</div>
<div class="feat-row">
<div class="feat-icon">🛡️</div>
<div><span class="feat-title">Highway Safety Radar</span><span class="feat-sub">Accident risk zones, road conditions &amp; emergency helplines</span></div>
</div>
<div class="feat-row">
<div class="feat-icon">📍</div>
<div><span class="feat-title">Exact Direct GPS Locations</span><span class="feat-sub">Coordinate pins to verified hotels, attractions &amp; dining</span></div>
</div>
<div class="feat-row">
<div class="feat-icon">⛅</div>
<div><span class="feat-title">Live Weather Radar</span><span class="feat-sub">Temperature, precipitation alerts &amp; best visiting windows</span></div>
</div>
</div>
<div class="trust-bar">
<div class="trust-item"><span class="trust-num">30+</span><span class="trust-lbl">Destinations</span></div>
<div class="trust-item"><span class="trust-num">600+</span><span class="trust-lbl">Verified Places</span></div>
<div class="trust-item"><span class="trust-num">100%</span><span class="trust-lbl">Curated Data</span></div>
<div class="trust-item"><span class="trust-num">4.9 ★</span><span class="trust-lbl">Rating</span></div>
</div>
</div>
</div>
""", unsafe_allow_html=True)

# ══════════════════════ RIGHT AUTH COLUMN ═════════════════════════
with col_form:
    client_ctx = st.session_state["auth_client_ctx"]
    tab_in, tab_up = st.tabs(["🔑  Sign In", "✨  Create Account"])

    # ── TAB 1: SIGN IN / OTP LOGIN / FORGOT PASSWORD ───────────
    with tab_in:
        if st.session_state.pop("reset_success_notice", False):
            st.success("✅ Your password has been reset. Please sign in with your new password.")

        s_view = st.session_state.get("signin_view", "password")

        # Mode switcher for Password Login vs OTP Login (when not inside Forgot Password)
        if s_view in ("password", "otp"):
            m1, m2 = st.columns(2, gap="small")
            with m1:
                if st.button(
                    "🔐 Password Login",
                    key="mode_pw_btn",
                    type="primary" if s_view == "password" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["signin_view"] = "password"
                    st.rerun()
            with m2:
                if st.button(
                    "📧 OTP Login",
                    key="mode_otp_btn",
                    type="primary" if s_view == "otp" else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["signin_view"] = "otp"
                    st.rerun()
            st.write("")

        # ── VIEW A: PASSWORD LOGIN ─────────────────────────────
        if s_view == "password":
            st.markdown("""
<p class="card-title">Welcome back 👋</p>
<p class="card-sub">Access your saved itineraries, trip planner &amp; highway safety radar.</p>
""", unsafe_allow_html=True)

            with st.form("signin_form", clear_on_submit=False):
                email_in = st.text_input(
                    "Email Address",
                    placeholder="name@example.com",
                    key="signin_email"
                )
                pass_in = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your account password",
                    key="signin_pass"
                )
                st.write("")
                submit_in = st.form_submit_button(
                    "🚀  Sign In to Travel Portal",
                    use_container_width=True,
                    type="primary"
                )

            if submit_in:
                if not email_in or not pass_in:
                    st.error("⚠️ Please enter both your email and password.")
                else:
                    user = authenticate_user(email_in.strip(), pass_in)
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.success(f"✅ Welcome back, **{user['name']}**! Redirecting…")
                        st.rerun()
                    else:
                        st.error("❌ Invalid credentials. Check your email or password.")

            if st.button("🔑 Forgot Password?", key="forgot_pw_link", use_container_width=False):
                st.session_state["signin_view"] = "forgot"
                st.session_state["fp_stage"] = "request"
                st.session_state.pop("fp_reset_token", None)
                st.rerun()

            # Quick demo access
            st.markdown("""
<div class="demo-box">
<span class="demo-lbl">⚡ Quick Demo Access</span>
<p class="demo-txt">Test immediately without typing — click below to launch as Gowtham Reddy.</p>
</div>
""", unsafe_allow_html=True)

            if st.button("⚡  1-Click Demo Login", use_container_width=True, key="quick_demo_btn"):
                conn = get_connection()
                row = conn.execute(
                    "SELECT * FROM users WHERE email = 'vanamgowthamreddy33@gmail.com'"
                ).fetchone()
                if not row:
                    row = conn.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1").fetchone()
                if row:
                    user_dict = dict(row)
                    user_dict.pop("password_hash", None)
                    st.session_state["authenticated"] = True
                    st.session_state["user"] = user_dict
                    st.success(f"✅ Logged in as **{user_dict['name']}**!")
                    st.rerun()

        # ── VIEW B: LOGIN WITH EMAIL OTP ───────────────────────
        elif s_view == "otp":
            st.markdown("""
<p class="card-title">Passwordless Sign In 📧</p>
<p class="card-sub">Receive a secure 6-digit one-time verification code via email (expires in 5 minutes).</p>
""", unsafe_allow_html=True)

            if st.session_state["otp_login_stage"] == "request":
                with st.form("otp_request_form", clear_on_submit=False):
                    otp_email_in = st.text_input(
                        "Registered Email Address",
                        placeholder="name@example.com",
                        key="otp_login_email_input"
                    )
                    st.write("")
                    send_otp_btn = st.form_submit_button("📨  Send OTP", type="primary", use_container_width=True)

                if send_otp_btn:
                    with st.spinner("Sending verification code…"):
                        res = request_otp(otp_email_in, "login", client_context=client_ctx)
                    if res.get("success"):
                        st.session_state["otp_login_email"] = otp_email_in.strip().lower()
                        st.session_state["otp_login_stage"] = "verify"
                        st.session_state["otp_login_msg"] = res["message"]
                        st.rerun()
                    else:
                        st.error(f"❌ {res.get('message', 'Unable to send OTP.')}")
            else:
                target_email = st.session_state.get("otp_login_email", "")
                if st.session_state.get("otp_login_msg"):
                    st.info(f"📩 {st.session_state['otp_login_msg']}")

                with st.form("otp_verify_form", clear_on_submit=False):
                    otp_code_in = st.text_input(
                        "6-Digit Verification Code",
                        max_chars=6,
                        placeholder="Enter 6-digit code",
                        key="otp_login_code_input"
                    )
                    verify_otp_btn = st.form_submit_button("✅  Verify OTP & Sign In", type="primary", use_container_width=True)

                if verify_otp_btn:
                    with st.spinner("Verifying code…"):
                        vres = authenticate_with_otp(target_email, otp_code_in)
                    if vres.get("success"):
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = vres["user"]
                        st.session_state["otp_login_stage"] = "request"
                        st.success(f"✅ Welcome back, **{vres['user']['name']}**! Redirecting…")
                        st.rerun()
                    else:
                        st.error(f"❌ {vres.get('message', 'Verification failed.')}")

                cooldown = get_resend_cooldown_remaining(target_email, "login")
                rc1, rc2 = st.columns(2, gap="small")
                with rc1:
                    resend_lbl = f"🔄 Resend OTP ({cooldown}s)" if cooldown > 0 else "🔄 Resend OTP"
                    if st.button(resend_lbl, key="otp_login_resend", disabled=(cooldown > 0), use_container_width=True):
                        with st.spinner("Sending new code…"):
                            rres = request_otp(target_email, "login", client_context=client_ctx)
                        if rres.get("success"):
                            st.session_state["otp_login_msg"] = rres["message"]
                            st.rerun()
                        else:
                            st.error(f"❌ {rres.get('message', 'Unable to resend OTP.')}")
                with rc2:
                    if st.button("⬅️ Back to Login", key="otp_login_back", use_container_width=True):
                        st.session_state["otp_login_stage"] = "request"
                        st.session_state["signin_view"] = "password"
                        st.rerun()

        # ── VIEW C: FORGOT PASSWORD ────────────────────────────
        elif s_view == "forgot":
            st.markdown("""
<p class="card-title">Reset Your Password 🔐</p>
<p class="card-sub">Verify your registered email with a 6-digit OTP to set a new password.</p>
""", unsafe_allow_html=True)

            fp_stage = st.session_state.get("fp_stage", "request")

            if fp_stage == "request":
                with st.form("fp_request_form", clear_on_submit=False):
                    fp_email_in = st.text_input(
                        "Registered Email Address",
                        placeholder="name@example.com",
                        key="fp_email_input"
                    )
                    st.write("")
                    fp_send_btn = st.form_submit_button("📨  Send Reset OTP", type="primary", use_container_width=True)

                if fp_send_btn:
                    with st.spinner("Sending password reset code…"):
                        res = request_otp(fp_email_in, "password_reset", client_context=client_ctx)
                    if res.get("success"):
                        st.session_state["fp_email"] = fp_email_in.strip().lower()
                        st.session_state["fp_stage"] = "verify"
                        st.session_state["fp_msg"] = res["message"]
                        st.rerun()
                    else:
                        st.error(f"❌ {res.get('message', 'Unable to send reset code.')}")

            elif fp_stage == "verify":
                fp_email = st.session_state.get("fp_email", "")
                if st.session_state.get("fp_msg"):
                    st.info(f"📩 {st.session_state['fp_msg']}")

                with st.form("fp_verify_form", clear_on_submit=False):
                    fp_otp_in = st.text_input(
                        "6-Digit Reset Code",
                        max_chars=6,
                        placeholder="Enter 6-digit code",
                        key="fp_otp_input"
                    )
                    fp_verify_btn = st.form_submit_button("✅  Verify OTP", type="primary", use_container_width=True)

                if fp_verify_btn:
                    with st.spinner("Verifying reset code…"):
                        vres = verify_password_reset_otp(fp_email, fp_otp_in)
                    if vres.get("success"):
                        st.session_state["fp_reset_token"] = vres["reset_token"]
                        st.session_state["fp_stage"] = "reset"
                        st.rerun()
                    else:
                        st.error(f"❌ {vres.get('message', 'Invalid or expired code.')}")

                cooldown = get_resend_cooldown_remaining(fp_email, "password_reset")
                fc1, fc2 = st.columns(2, gap="small")
                with fc1:
                    r_lbl = f"🔄 Resend OTP ({cooldown}s)" if cooldown > 0 else "🔄 Resend OTP"
                    if st.button(r_lbl, key="fp_resend_btn", disabled=(cooldown > 0), use_container_width=True):
                        with st.spinner("Resending reset code…"):
                            rres = request_otp(fp_email, "password_reset", client_context=client_ctx)
                        if rres.get("success"):
                            st.session_state["fp_msg"] = rres["message"]
                            st.rerun()
                        else:
                            st.error(f"❌ {rres.get('message', 'Unable to resend code.')}")
                with fc2:
                    if st.button("⬅️ Change Email", key="fp_change_email", use_container_width=True):
                        st.session_state["fp_stage"] = "request"
                        st.rerun()

            elif fp_stage == "reset":
                fp_email = st.session_state.get("fp_email", "")
                show_fp_pw = st.checkbox("👁️ Show Passwords", key="fp_show_pw")
                pw_type = "default" if show_fp_pw else "password"

                with st.form("fp_reset_form", clear_on_submit=False):
                    new_pw = st.text_input(
                        "New Password (min. 8 chars, letters + numbers)",
                        type=pw_type,
                        placeholder="Enter a strong new password",
                        key="fp_new_pw"
                    )
                    confirm_pw = st.text_input(
                        "Confirm New Password",
                        type=pw_type,
                        placeholder="Re-enter new password",
                        key="fp_confirm_pw"
                    )
                    if new_pw:
                        strong, s_msg = validate_password_strength(new_pw)
                        st.caption(f"{'🟢' if strong else '🟡'} {s_msg}")
                    fp_reset_btn = st.form_submit_button("🔐  Reset Password", type="primary", use_container_width=True)

                if fp_reset_btn:
                    with st.spinner("Updating password…"):
                        rres = reset_password_with_token(
                            fp_email,
                            st.session_state.get("fp_reset_token", ""),
                            new_pw,
                            confirm_pw,
                        )
                    if rres.get("success"):
                        st.session_state.pop("fp_reset_token", None)
                        st.session_state["fp_stage"] = "request"
                        st.session_state["signin_view"] = "password"
                        st.session_state["reset_success_notice"] = True
                        st.rerun()
                    else:
                        st.error(f"❌ {rres.get('message', 'Unable to reset password.')}")

            if st.button("⬅️ Back to Login", key="fp_back_to_login", use_container_width=True):
                st.session_state["fp_stage"] = "request"
                st.session_state.pop("fp_reset_token", None)
                st.session_state["signin_view"] = "password"
                st.rerun()

        st.markdown("""
<div class="sec-foot">🔒 Protected with salted PBKDF2-HMAC &amp; keyed OTP hashing · Safe &amp; private</div>
""", unsafe_allow_html=True)

    # ── TAB 2: CREATE ACCOUNT (WITH EMAIL OTP VERIFICATION) ─────
    with tab_up:
        st.markdown("""
<p class="card-title">Join SmartTravel AI 🌟</p>
<p class="card-sub">Create your free account — verify your email to activate your travel portal.</p>
""", unsafe_allow_html=True)

        if st.session_state["reg_stage"] == "form":
            show_reg_pw = st.checkbox("👁️ Show Passwords", key="reg_show_pw")
            reg_pw_type = "default" if show_reg_pw else "password"

            with st.form("signup_form", clear_on_submit=False):
                name_up = st.text_input(
                    "Full Name",
                    placeholder="e.g. Gowtham Reddy",
                    key="signup_name"
                )
                email_up = st.text_input(
                    "Email Address",
                    placeholder="name@example.com",
                    key="signup_email"
                )
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    pass_up = st.text_input(
                        "Password (8+ chars, A-Z & 0-9)",
                        type=reg_pw_type,
                        placeholder="At least 8 characters",
                        key="signup_pass"
                    )
                with col_p2:
                    pass_up2 = st.text_input(
                        "Confirm Password",
                        type=reg_pw_type,
                        placeholder="Confirm password",
                        key="signup_pass2"
                    )
                st.write("")
                submit_up = st.form_submit_button(
                    "📨  Create Account & Send Verification OTP",
                    use_container_width=True,
                    type="primary"
                )

            if submit_up:
                if not name_up or not email_up or not pass_up or not pass_up2:
                    st.error("⚠️ Please fill in all required fields.")
                elif pass_up != pass_up2:
                    st.error("❌ Passwords do not match.")
                else:
                    with st.spinner("Sending verification email…"):
                        rres = start_registration_with_otp(
                            name_up, email_up, pass_up, client_context=client_ctx
                        )
                    if rres.get("success"):
                        st.session_state["reg_email"] = email_up.strip().lower()
                        st.session_state["reg_stage"] = "verify"
                        st.session_state["reg_msg"] = rres["message"]
                        st.rerun()
                    else:
                        st.error(f"❌ {rres.get('message', 'Registration failed.')}")
        else:
            reg_email = st.session_state.get("reg_email", "")
            st.info(f"📩 {st.session_state.get('reg_msg', f'Enter the 6-digit code sent to {escape(reg_email)}')}")

            with st.form("signup_verify_form", clear_on_submit=False):
                reg_otp_in = st.text_input(
                    "6-Digit Email Verification Code",
                    max_chars=6,
                    placeholder="Enter 6-digit code",
                    key="reg_otp_input"
                )
                reg_verify_btn = st.form_submit_button("✅  Verify OTP & Activate Account", type="primary", use_container_width=True)

            if reg_verify_btn:
                with st.spinner("Activating account…"):
                    cres = complete_registration_with_otp(reg_email, reg_otp_in)
                if cres.get("success"):
                    st.session_state["authenticated"] = True
                    st.session_state["user"] = cres["user"]
                    st.session_state["reg_stage"] = "form"
                    st.success(f"🎉 Email verified! Welcome, **{cres['user']['name']}**!")
                    st.rerun()
                else:
                    st.error(f"❌ {cres.get('message', 'Verification failed.')}")

            cooldown = get_resend_cooldown_remaining(reg_email, "register")
            rc1, rc2 = st.columns(2, gap="small")
            with rc1:
                r_lbl = f"🔄 Resend OTP ({cooldown}s)" if cooldown > 0 else "🔄 Resend OTP"
                if st.button(r_lbl, key="reg_resend_btn", disabled=(cooldown > 0), use_container_width=True):
                    with st.spinner("Resending verification code…"):
                        rres = request_otp(reg_email, "register", client_context=client_ctx)
                    if rres.get("success"):
                        st.session_state["reg_msg"] = rres["message"]
                        st.rerun()
                    else:
                        st.error(f"❌ {rres.get('message', 'Unable to resend OTP.')}")
            with rc2:
                if st.button("⬅️ Back to Sign Up", key="reg_back_btn", use_container_width=True):
                    st.session_state["reg_stage"] = "form"
                    st.rerun()

        st.markdown("""
<div class="perks-box">
✨ <strong>Included in Free Account:</strong><br>
• Unlimited AI day-by-day itineraries<br>
• Direct Google Maps GPS pins for hotels &amp; dining<br>
• Real-time weather &amp; highway blackspot radar
</div>
<div class="sec-foot">🛡️ Email-verified accounts · No spam, instant activation</div>
""", unsafe_allow_html=True)
