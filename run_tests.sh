#!/bin/bash

# GraphRAG Test Runner

echo "╔═══════════════════════════════════════════════════════╗"
echo "║                                                       ║"
echo "║           🧪 GraphRAG Test Suite 🧪                  ║"
echo "║                                                       ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🔧 Activating virtual environment..."
    source venv/bin/activate
fi

# Install test dependencies
echo "📥 Installing test dependencies..."
pip install -q pytest pytest-asyncio pytest-cov

# Parse command line arguments
TEST_TYPE="${1:-all}"

case $TEST_TYPE in
    unit)
        echo "🧪 Running unit tests only..."
        pytest -m unit tests/
        ;;
    integration)
        echo "🧪 Running integration tests..."
        pytest -m integration tests/
        ;;
    e2e)
        echo "🧪 Running end-to-end tests..."
        pytest -m e2e tests/
        ;;
    coverage)
        echo "🧪 Running all tests with coverage..."
        pytest --cov=src --cov-report=html --cov-report=term tests/
        echo ""
        echo "📊 Coverage report generated in htmlcov/index.html"
        ;;
    all)
        echo "🧪 Running all tests..."
        pytest tests/
        ;;
    *)
        echo "❌ Unknown test type: $TEST_TYPE"
        echo ""
        echo "Usage: ./run_tests.sh [unit|integration|e2e|coverage|all]"
        echo ""
        echo "Examples:"
        echo "  ./run_tests.sh          # Run all tests"
        echo "  ./run_tests.sh unit     # Run unit tests only"
        echo "  ./run_tests.sh coverage # Run with coverage report"
        exit 1
        ;;
esac

TEST_EXIT_CODE=$?

echo ""
if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo "✅ All tests passed!"
else
    echo "❌ Some tests failed. Exit code: $TEST_EXIT_CODE"
fi

exit $TEST_EXIT_CODE
