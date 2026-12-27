import re
import streamlit as st
import time
from streamlit_cookies_controller import CookieController

from utils.broker_client import (
    signup_user,
    login_user,
    get_user_profile,
    logout_user,
    request_password_otp,
    verify_password_otp,
    reset_user_password,
)

cookie_controller = CookieController()


# =====================================================
# AUTHENTICATION INITIALIZATION
# =====================================================


def initialize_auth():

    if "session_token" not in st.session_state:
        st.session_state.session_token = None

    if "username" not in st.session_state:
        st.session_state.username = None

    if not st.session_state.session_token:

        # Wait for browser cookies to load
        cookie_controller.getAll()
        time.sleep(1)

        saved_token = cookie_controller.get("session_token")

        if saved_token:

            try:

                user_profile = get_user_profile(saved_token)

                st.session_state.session_token = saved_token
                st.session_state.username = user_profile.get("username")

            except Exception:

                cookie_controller.remove("session_token")

                st.session_state.session_token = None
                st.session_state.username = None


# =====================================================
# EMAIL VALIDATION
# =====================================================


def validate_email(email):

    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    return re.match(pattern, email) is not None


# =====================================================
# PASSWORD STRENGTH
# =====================================================


def password_strength(password):

    score = 0

    if len(password) >= 12:
        score += 1

    if re.search(r"[A-Z]", password):
        score += 1

    if re.search(r"[a-z]", password):
        score += 1

    if re.search(r"[0-9]", password):
        score += 1

    if re.search(r"[^A-Za-z0-9]", password):
        score += 1

    if score <= 2:
        return score, "Weak"

    elif score <= 3:
        return score, "Medium"

    else:
        return score, "Strong"


# =====================================================
# AUTHENTICATION PAGE
# =====================================================


def show_auth_page():

    initialize_auth()

    # -------------------------------------------------
    # CUSTOM AUTH CSS
    # -------------------------------------------------

    st.markdown(
        """
        <style>

        .auth-brand {
            padding: 35px 25px;
            border-radius: 18px;
            background: linear-gradient(145deg, #111827, #1d4ed8);
            color: white;
            min-height: 410px;
        }

        .auth-brand h1 {
            color: white !important;
            font-size: 34px !important;
            font-weight: 800 !important;
            line-height: 1.3;
        }

        .auth-brand p {
            color: #dbeafe !important;
            font-size: 15px;
            line-height: 1.8;
        }

        .auth-tag {
            display: inline-block;
            background: rgba(255,255,255,0.12);
            color: white;
            padding: 7px 13px;
            border-radius: 20px;
            font-size: 12px;
            margin-bottom: 25px;
        }

        .auth-feature {
            margin-top: 27px;
            padding: 12px 0;
            border-top: 1px solid rgba(255,255,255,0.18);
            color: #eff6ff;
            font-size: 14px;
        }

        .auth-heading {
            font-size: 29px;
            font-weight: 800;
            color: #172554;
            margin-bottom: 5px;
        }

        .auth-subheading {
            color: #64748b;
            font-size: 14px;
            margin-bottom: 25px;
        }

        .auth-footer {
            text-align: center;
            color: #64748b;
            font-size: 12px;
            margin-top: 25px;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # -------------------------------------------------
    # MAIN LAYOUT
    # -------------------------------------------------

    left_col, right_col = st.columns([1, 1.15], gap="large")

    # -------------------------------------------------
    # LEFT BRANDING PANEL
    # -------------------------------------------------

    with left_col:

        st.html("""
        <div class="auth-brand">

            <div class="auth-tag">
                ✨ SMARTER DATABASE MANAGEMENT
            </div>

            <h1>
                Your Data.<br>
                Your Questions.<br>
                Instant SQL.
            </h1>

            <p>
                Transform natural language into SQL queries
                with the power of Artificial Intelligence.
                Explore your database without writing
                complex SQL manually.
            </p>

            <div class="auth-feature">
                🤖 &nbsp; AI-powered SQL generation
            </div>

            <div class="auth-feature">
                🗄️ &nbsp; SQLite and MySQL connectivity
            </div>

            <div class="auth-feature">
                📊 &nbsp; Interactive data analytics
            </div>

            <div class="auth-feature">
                🔒 &nbsp; Read-only query execution
            </div>

        </div>
        """)

    # -------------------------------------------------
    # RIGHT AUTHENTICATION PANEL
    # -------------------------------------------------

    with right_col:

        st.markdown(
            '<div class="auth-heading">Welcome Back 👋</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="auth-subheading">'
            "Access your intelligent SQL workspace."
            "</div>",
            unsafe_allow_html=True,
        )

        # Login / Signup selector

        if "auth_mode" not in st.session_state:
            st.session_state.auth_mode = "Login"

        tab1, tab2 = st.columns(2)

        with tab1:
            if st.button(
                "🔐 Login",
                use_container_width=True,
                type=(
                    "primary" if st.session_state.auth_mode == "Login" else "secondary"
                ),
            ):
                st.session_state.auth_mode = "Login"
                st.rerun()

        with tab2:
            if st.button(
                "✨ Sign Up",
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.auth_mode == "Sign Up"
                    else "secondary"
                ),
            ):
                st.session_state.auth_mode = "Sign Up"
                st.rerun()

        auth_mode = st.session_state.auth_mode

        # =================================================
        # LOGIN
        # =================================================

        if auth_mode == "Login":

            if "show_forgot_password" not in st.session_state:
                st.session_state.show_forgot_password = False

            if "password_reset_step" not in st.session_state:
                st.session_state.password_reset_step = "email"

            # ---------------------------------------------
            # NORMAL LOGIN
            # ---------------------------------------------

            if not st.session_state.show_forgot_password:

                st.markdown("### Sign in to your account")

                with st.form("login_form"):

                    email = (
                        st.text_input(
                            "Email Address",
                            placeholder="you@example.com",
                        )
                        .strip()
                        .lower()
                    )

                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password",
                    )

                    login_button = st.form_submit_button(
                        "Login →",
                        use_container_width=True,
                        type="primary",
                    )

                if login_button:

                    if not email or not password:
                        st.warning("Please enter both email and password.")

                    elif not validate_email(email):
                        st.warning("Please enter a valid email address.")

                    else:

                        try:

                            with st.spinner("Signing you in..."):

                                response = login_user(email, password)

                            st.session_state.session_token = response["session_token"]
                            st.session_state.username = response["username"]

                            cookie_controller.set(
                                "session_token",
                                response["session_token"],
                            )

                            st.success("Login successful!")

                            time.sleep(0.5)
                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

                if st.button(
                    "🔑 Forgot Password?",
                    key="forgot_password_button",
                ):

                    st.session_state.show_forgot_password = True
                    st.session_state.password_reset_step = "email"
                    st.rerun()

                st.markdown(
                    """
                    <div class="auth-footer">
                        Secure authentication powered by AI SQL Assistant.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # ---------------------------------------------
            # FORGOT PASSWORD
            # ---------------------------------------------

            else:

                st.markdown("### 🔑 Reset Your Password")

                # STEP 1: EMAIL

                if st.session_state.password_reset_step == "email":

                    st.write("Enter your registered email address to receive an OTP.")

                    with st.form("forgot_email_form"):

                        reset_email = (
                            st.text_input(
                                "Registered Email",
                                placeholder="you@example.com",
                            )
                            .strip()
                            .lower()
                        )

                        send_otp_button = st.form_submit_button(
                            "Send OTP",
                            use_container_width=True,
                            type="primary",
                        )

                    if send_otp_button:

                        if not validate_email(reset_email):

                            st.warning("Please enter a valid email address.")

                        else:

                            try:

                                with st.spinner("Sending OTP to your email..."):

                                    request_password_otp(reset_email)

                                st.session_state.reset_email = reset_email
                                st.session_state.password_reset_step = "otp"

                                st.success("OTP sent successfully!")

                                st.rerun()

                            except Exception as e:
                                st.error(str(e))

                # STEP 2: VERIFY OTP

                elif st.session_state.password_reset_step == "otp":

                    st.info(f"An OTP has been sent to {st.session_state.reset_email}")

                    with st.form("verify_otp_form"):

                        otp = st.text_input(
                            "Enter 6-digit OTP",
                            max_chars=6,
                            placeholder="123456",
                        )

                        verify_button = st.form_submit_button(
                            "Verify OTP",
                            use_container_width=True,
                            type="primary",
                        )

                    if verify_button:

                        if not otp.isdigit() or len(otp) != 6:

                            st.warning("Please enter a valid 6-digit OTP.")

                        else:

                            try:

                                with st.spinner("Verifying OTP..."):

                                    verify_password_otp(
                                        st.session_state.reset_email,
                                        otp,
                                    )

                                st.session_state.verified_otp = otp
                                st.session_state.password_reset_step = "reset"

                                st.success("OTP verified successfully!")

                                st.rerun()

                            except Exception as e:
                                st.error(str(e))

                    if st.button(
                        "Resend OTP",
                        key="resend_password_otp",
                    ):

                        try:

                            request_password_otp(st.session_state.reset_email)

                            st.success("A new OTP has been sent!")

                        except Exception as e:
                            st.error(str(e))

                # STEP 3: RESET PASSWORD

                elif st.session_state.password_reset_step == "reset":

                    st.success("OTP verified! Set your new password.")

                    with st.form("reset_password_form"):

                        new_password = st.text_input(
                            "New Password",
                            type="password",
                            placeholder="Minimum 12 characters",
                        )

                        confirm_new_password = st.text_input(
                            "Confirm New Password",
                            type="password",
                            placeholder="Re-enter your password",
                        )

                        reset_button = st.form_submit_button(
                            "Reset Password",
                            use_container_width=True,
                            type="primary",
                        )

                    if reset_button:

                        if not new_password or not confirm_new_password:

                            st.warning("Please fill in both password fields.")

                        elif len(new_password) < 12:

                            st.warning("Password must contain at least 12 characters.")

                        elif new_password != confirm_new_password:

                            st.error("Passwords do not match.")

                        else:

                            try:

                                with st.spinner("Updating your password..."):

                                    reset_user_password(
                                        st.session_state.reset_email,
                                        st.session_state.verified_otp,
                                        new_password,
                                    )

                                st.session_state.show_forgot_password = False
                                st.session_state.password_reset_step = "email"

                                st.session_state.pop("reset_email", None)
                                st.session_state.pop("verified_otp", None)

                                st.success(
                                    "Password reset successful! "
                                    "You can now login with your new password."
                                )

                                st.rerun()

                            except Exception as e:
                                st.error(str(e))

                # BACK TO LOGIN

                if st.button(
                    "← Back to Login",
                    key="back_to_login",
                ):

                    st.session_state.show_forgot_password = False
                    st.session_state.password_reset_step = "email"

                    st.session_state.pop("reset_email", None)
                    st.session_state.pop("verified_otp", None)

                    st.rerun()
        # =================================================
        # SIGNUP
        # =================================================

        else:

            st.markdown("### Create your account")

            username = st.text_input(
                "Username",
                placeholder="Enter your username",
                key="auth_signup_username",
            ).strip()

            signup_email = (
                st.text_input(
                    "Email Address",
                    placeholder="you@example.com",
                    key="auth_signup_email",
                )
                .strip()
                .lower()
            )

            signup_password = st.text_input(
                "Password",
                type="password",
                placeholder="Minimum 12 characters",
                key="auth_signup_password",
            )

            # Password strength indicator

            if signup_password:

                score, strength = password_strength(signup_password)

                colors = {
                    "Weak": "#ef4444",
                    "Medium": "#f59e0b",
                    "Strong": "#22c55e",
                }

                st.markdown(
                    f"""
                    <div style="
                        margin-top:5px;
                        margin-bottom:15px;
                        font-size:13px;
                        color:{colors[strength]};
                        font-weight:700;
                    ">
                        Password Strength: {strength}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.progress(score / 5)

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your password",
                key="auth_confirm_password",
            )

            signup_button = st.button(
                "Create Account →",
                use_container_width=True,
                type="primary",
                key="auth_signup_button",
            )

            if signup_button:

                if (
                    not username
                    or not signup_email
                    or not signup_password
                    or not confirm_password
                ):

                    st.warning("Please fill in all fields.")

                elif not validate_email(signup_email):

                    st.warning("Please enter a valid email address.")

                elif len(signup_password) < 12:

                    st.warning("Password must contain at least 12 characters.")

                elif signup_password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    try:

                        with st.spinner("Creating your account..."):

                            response = signup_user(
                                username,
                                signup_email,
                                signup_password,
                            )

                        st.session_state.session_token = response["session_token"]

                        st.session_state.username = response["username"]

                        cookie_controller.set(
                            "session_token",
                            response["session_token"],
                        )

                        st.success("Account created successfully!")

                        time.sleep(0.5)

                        st.rerun()

                    except Exception as e:

                        st.error(str(e))

            st.markdown(
                """
                <div class="auth-footer">
                    By creating an account, you can securely
                    access your personal SQL workspace.
                </div>
                """,
                unsafe_allow_html=True,
            )


# =====================================================
# LOGOUT
# =====================================================


def show_logout_button():

    if st.session_state.get("session_token"):

        username = st.session_state.get("username", "User")
        initial = username[0].upper() if username else "U"

    st.sidebar.html(f"""
    <div style="
        background: linear-gradient(145deg, #1e293b, #334155);
        border: 1px solid #475569;
        border-radius: 12px;
        padding: 12px;
        margin: 8px 0;
        text-align: center;
    ">

        <div style="
            color: #93c5fd;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.5px;
            margin-bottom: 10px;
        ">
            ACCOUNT PROFILE
        </div>

        <div style="
            width: 42px;
            height: 42px;
            border-radius: 50%;
            background: #2563eb;
            color: white;
            font-size: 19px;
            font-weight: 800;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: auto;
        ">
            {initial}
        </div>

        <div style="
            color: white;
            font-size: 14px;
            font-weight: 700;
            margin-top: 8px;
        ">
            {username}
        </div>

        <div style="
            color: #86efac;
            font-size: 11px;
            margin-top: 4px;
        ">
            ● Active
        </div>

    </div>
    """)

    if st.sidebar.button(
        "↪ Logout",
        use_container_width=True,
        key="sidebar_logout",
    ):

        try:
            logout_user(st.session_state.session_token)
        except Exception:
            pass

        cookie_controller.remove("session_token")

        st.session_state.session_token = None
        st.session_state.username = None

        st.rerun()
