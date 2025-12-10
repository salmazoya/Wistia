"""
Health Check Endpoint for Wistia Analytics Dashboard
Provides health status for monitoring and load balancers
"""

import os
import sys
import json
import psycopg2
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HealthChecker:
    """Health check for dashboard components"""

    def __init__(self):
        """Initialize health checker"""
        self.status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {}
        }

    def check_database(self) -> bool:
        """
        Check Redshift database connectivity

        Returns:
            True if database is accessible, False otherwise
        """
        try:
            # Get connection details from environment or secrets
            host = os.getenv("REDSHIFT_HOST", "")
            port = os.getenv("REDSHIFT_PORT", "5439")
            database = os.getenv("REDSHIFT_DATABASE", "wistia_dw")
            user = os.getenv("REDSHIFT_USER", "")
            password = os.getenv("REDSHIFT_PASSWORD", "")

            if not all([host, user, password]):
                logger.warning("Database credentials not found in environment")
                self.status["checks"]["database"] = {
                    "status": "unknown",
                    "message": "Credentials not configured"
                }
                return False

            # Test connection
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=database,
                user=user,
                password=password,
                connect_timeout=5
            )

            # Test query
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            conn.close()

            self.status["checks"]["database"] = {
                "status": "healthy",
                "message": "Database connection successful"
            }
            logger.info("Database health check: PASS")
            return True

        except psycopg2.OperationalError as e:
            self.status["checks"]["database"] = {
                "status": "unhealthy",
                "message": f"Connection failed: {str(e)}"
            }
            self.status["status"] = "unhealthy"
            logger.error(f"Database health check: FAIL - {str(e)}")
            return False

        except Exception as e:
            self.status["checks"]["database"] = {
                "status": "error",
                "message": f"Error: {str(e)}"
            }
            self.status["status"] = "unhealthy"
            logger.error(f"Database health check: ERROR - {str(e)}")
            return False

    def check_streamlit(self) -> bool:
        """
        Check Streamlit application status

        Returns:
            True if Streamlit is running, False otherwise
        """
        try:
            import streamlit as st

            self.status["checks"]["streamlit"] = {
                "status": "healthy",
                "version": st.__version__,
                "message": "Streamlit is running"
            }
            logger.info("Streamlit health check: PASS")
            return True

        except ImportError:
            self.status["checks"]["streamlit"] = {
                "status": "unhealthy",
                "message": "Streamlit not installed"
            }
            self.status["status"] = "unhealthy"
            logger.error("Streamlit health check: FAIL - Not installed")
            return False

        except Exception as e:
            self.status["checks"]["streamlit"] = {
                "status": "error",
                "message": f"Error: {str(e)}"
            }
            self.status["status"] = "unhealthy"
            logger.error(f"Streamlit health check: ERROR - {str(e)}")
            return False

    def check_dependencies(self) -> bool:
        """
        Check if all required dependencies are installed

        Returns:
            True if all dependencies are available, False otherwise
        """
        required_modules = [
            'streamlit',
            'pandas',
            'plotly',
            'psycopg2',
            'streamlit_authenticator'
        ]

        missing = []
        for module in required_modules:
            try:
                __import__(module)
            except ImportError:
                missing.append(module)

        if missing:
            self.status["checks"]["dependencies"] = {
                "status": "unhealthy",
                "message": f"Missing modules: {', '.join(missing)}"
            }
            self.status["status"] = "unhealthy"
            logger.error(f"Dependencies health check: FAIL - Missing: {missing}")
            return False

        self.status["checks"]["dependencies"] = {
            "status": "healthy",
            "message": "All dependencies installed"
        }
        logger.info("Dependencies health check: PASS")
        return True

    def check_files(self) -> bool:
        """
        Check if required application files exist

        Returns:
            True if all files exist, False otherwise
        """
        required_files = [
            'streamlit_app.py',
            'sql_queries.py',
            'streamlit_utils.py',
            'streamlit_auth.py'
        ]

        missing = [f for f in required_files if not os.path.exists(f)]

        if missing:
            self.status["checks"]["files"] = {
                "status": "unhealthy",
                "message": f"Missing files: {', '.join(missing)}"
            }
            self.status["status"] = "unhealthy"
            logger.error(f"Files health check: FAIL - Missing: {missing}")
            return False

        self.status["checks"]["files"] = {
            "status": "healthy",
            "message": "All required files present"
        }
        logger.info("Files health check: PASS")
        return True

    def run_all_checks(self) -> dict:
        """
        Run all health checks

        Returns:
            Dictionary with health status
        """
        logger.info("Starting health checks...")

        # Run all checks
        self.check_files()
        self.check_dependencies()
        self.check_streamlit()
        self.check_database()

        # Overall status
        all_healthy = all(
            check.get("status") == "healthy"
            for check in self.status["checks"].values()
        )

        if not all_healthy:
            self.status["status"] = "unhealthy"

        logger.info(f"Health check completed: {self.status['status']}")
        return self.status

    def get_json(self) -> str:
        """
        Get health status as JSON string

        Returns:
            JSON formatted health status
        """
        return json.dumps(self.status, indent=2)


def main():
    """Main function for standalone health check"""
    print("=" * 60)
    print("Wistia Analytics Dashboard - Health Check")
    print("=" * 60)

    checker = HealthChecker()
    status = checker.run_all_checks()

    print("\nHealth Status:")
    print(json.dumps(status, indent=2))

    # Exit with appropriate code
    if status["status"] == "healthy":
        print("\n✅ All health checks passed")
        sys.exit(0)
    else:
        print("\n❌ Some health checks failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
