#!/bin/bash
# Test runner script for Wistia Analytics Pipeline

set -e

echo "=================================="
echo "Wistia Analytics Pipeline - Tests"
echo "=================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check if virtual environment is activated
if [[ -z "$VIRTUAL_ENV" ]]; then
    print_warning "Virtual environment not detected. Activating..."
    if [ -d "venv" ]; then
        source venv/bin/activate
    else
        print_warning "Creating virtual environment..."
        python3 -m venv venv
        source venv/bin/activate
    fi
fi

# Install dependencies if needed
print_status "Checking dependencies..."
pip install -q -r requirements.txt

echo ""
print_status "Starting test execution..."
echo ""

# Parse command line arguments
TEST_TYPE=${1:-all}

case $TEST_TYPE in
    unit)
        print_status "Running unit tests only..."
        pytest tests/unit/ -m unit -v --cov=src --cov-report=term-missing
        ;;

    integration)
        print_status "Running integration tests only..."
        pytest tests/integration/ -m integration -v
        ;;

    fast)
        print_status "Running fast tests (excluding slow tests)..."
        pytest -m "not slow" -v
        ;;

    coverage)
        print_status "Running all tests with HTML coverage report..."
        pytest --cov=src --cov-report=html --cov-report=term-missing -v
        print_success "Coverage report generated in htmlcov/index.html"
        ;;

    specific)
        if [ -z "$2" ]; then
            print_warning "Usage: ./run_tests.sh specific <test_file_or_function>"
            exit 1
        fi
        print_status "Running specific test: $2"
        pytest "$2" -v
        ;;

    all|*)
        print_status "Running all tests..."
        pytest -v --cov=src --cov-report=term-missing
        ;;
esac

echo ""
print_success "Test execution completed!"
echo ""

# Print usage information
if [ "$TEST_TYPE" == "help" ] || [ "$TEST_TYPE" == "--help" ]; then
    echo "Usage: ./run_tests.sh [option]"
    echo ""
    echo "Options:"
    echo "  all          - Run all tests (default)"
    echo "  unit         - Run unit tests only"
    echo "  integration  - Run integration tests only"
    echo "  fast         - Run fast tests (skip slow tests)"
    echo "  coverage     - Run tests with HTML coverage report"
    echo "  specific     - Run specific test file or function"
    echo "  help         - Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./run_tests.sh                                    # Run all tests"
    echo "  ./run_tests.sh unit                               # Run unit tests"
    echo "  ./run_tests.sh coverage                           # Generate coverage report"
    echo "  ./run_tests.sh specific tests/unit/test_wistia_api.py"
fi
