"""
Authentication Module for Wistia Analytics Dashboard
Provides secure login/logout functionality with session management
"""

import streamlit as st
import yaml
from yaml.loader import SafeLoader
import streamlit_authenticator as stauth
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class StreamlitAuth:
    """Handles authentication for Streamlit dashboard"""

    def __init__(self, credentials_file: str = ".streamlit/credentials.yaml"):
        """
        Initialize authentication system

        Args:
            credentials_file: Path to credentials YAML file
        """
        self.credentials_file = credentials_file
        self.authenticator = None
        self._load_credentials()

    def _load_credentials(self):
        """Load credentials from YAML file"""
        try:
            credentials_path = Path(self.credentials_file)

            if not credentials_path.exists():
                logger.error(f"Credentials file not found: {self.credentials_file}")
                st.error(f"⚠️ Credentials file not found. Please contact administrator.")
                return

            with open(credentials_path) as file:
                config = yaml.load(file, Loader=SafeLoader)

            # Initialize authenticator
            self.authenticator = stauth.Authenticate(
                config['credentials'],
                config['cookie']['name'],
                config['cookie']['key'],
                config['cookie']['expiry_days'],
                config['preauthorized']
            )

            logger.info("Authentication system initialized successfully")

        except Exception as e:
            logger.error(f"Error loading credentials: {str(e)}", exc_info=True)
            st.error(f"⚠️ Error loading authentication system: {str(e)}")

    def login(self) -> tuple:
        """
        Display login form and handle authentication

        Returns:
            Tuple of (name, authentication_status, username)
        """
        if self.authenticator is None:
            return None, False, None

        try:
            name, authentication_status, username = self.authenticator.login(
                'Login',
                'main'
            )

            return name, authentication_status, username

        except Exception as e:
            logger.error(f"Login error: {str(e)}", exc_info=True)
            st.error(f"⚠️ Login error: {str(e)}")
            return None, False, None

    def logout(self):
        """Display logout button and handle logout"""
        if self.authenticator is None:
            return

        try:
            self.authenticator.logout('Logout', 'sidebar')
        except Exception as e:
            logger.error(f"Logout error: {str(e)}", exc_info=True)

    def check_authentication(self) -> bool:
        """
        Check if user is authenticated

        Returns:
            True if authenticated, False otherwise
        """
        return st.session_state.get('authentication_status', False)

    def get_username(self) -> str:
        """
        Get current username

        Returns:
            Username or None
        """
        return st.session_state.get('username', None)

    def get_name(self) -> str:
        """
        Get current user's name

        Returns:
            Name or None
        """
        return st.session_state.get('name', None)


def require_authentication(credentials_file: str = ".streamlit/credentials.yaml"):
    """
    Decorator/function to require authentication before accessing dashboard

    Args:
        credentials_file: Path to credentials YAML file

    Returns:
        StreamlitAuth instance if authenticated, None otherwise
    """
    # Initialize authentication
    auth = StreamlitAuth(credentials_file)

    # Check if already authenticated
    if 'authentication_status' not in st.session_state:
        st.session_state['authentication_status'] = None

    # If not authenticated, show login
    if not st.session_state.get('authentication_status'):
        # Display login page
        display_login_page(auth)
        return None

    # User is authenticated
    return auth


def display_login_page(auth: StreamlitAuth):
    """
    Display login page with branding

    Args:
        auth: StreamlitAuth instance
    """
    # Custom CSS for login page
    st.markdown("""
        <style>
        .login-container {
            max-width: 400px;
            margin: 100px auto;
            padding: 2rem;
            background-color: #f8f9fa;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        .login-header {
            text-align: center;
            color: #1f77b4;
            margin-bottom: 2rem;
        }
        .login-footer {
            text-align: center;
            margin-top: 2rem;
            color: #666;
            font-size: 0.9rem;
        }
        </style>
    """, unsafe_allow_html=True)

    # Header
    st.markdown("""
        <div class="login-header">
            <h1>🎬 Wistia Analytics</h1>
            <p>Video Analytics Dashboard</p>
        </div>
    """, unsafe_allow_html=True)

    # Login form
    name, authentication_status, username = auth.login()

    # Handle authentication status
    if authentication_status is False:
        st.error('❌ Username/password is incorrect')
        logger.warning(f"Failed login attempt")

    elif authentication_status is None:
        st.info('👋 Please enter your username and password')

    elif authentication_status:
        # Successful login - redirect will happen automatically
        st.success(f'✅ Welcome {name}!')
        logger.info(f"User {username} logged in successfully")
        st.rerun()

    # Footer
    st.markdown("""
        <div class="login-footer">
            <p>🔒 Secure Authentication</p>
            <p><small>For access, please contact your administrator</small></p>
        </div>
    """, unsafe_allow_html=True)

    # Stop execution here - don't show dashboard
    st.stop()


def display_user_info(auth: StreamlitAuth):
    """
    Display user info in sidebar

    Args:
        auth: StreamlitAuth instance
    """
    with st.sidebar:
        st.divider()
        st.markdown(f"**👤 User:** {auth.get_name()}")
        st.markdown(f"**🔑 Username:** {auth.get_username()}")

        # Logout button
        if st.button("🚪 Logout", use_container_width=True):
            auth.logout()
            st.rerun()


# Utility function to generate password hash
def generate_password_hash(password: str) -> str:
    """
    Generate argon2 hash for password

    Args:
        password: Plain text password

    Returns:
        Hashed password
    """
    import streamlit_authenticator as stauth
    return stauth.Hasher([password]).generate()[0]


if __name__ == "__main__":
    # Example: Generate password hashes
    print("Password Hash Generator")
    print("-" * 50)

    passwords = ["admin123", "user123", "viewer123"]

    for pwd in passwords:
        hashed = generate_password_hash(pwd)
        print(f"Password: {pwd}")
        print(f"Hash: {hashed}")
        print("-" * 50)
