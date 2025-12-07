#!/bin/bash

# GraphRAG Application Launcher

echo "╔═══════════════════════════════════════════════════════╗"
echo "║                                                       ║"
echo "║        🧠 GraphRAG Knowledge Base System 🧠          ║"
echo "║                                                       ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found!"
    echo ""
    echo "Please create a .env file with the following variables:"
    echo "  OPENAI_API_KEY=your_openai_api_key"
    echo "  NEO4J_URI=bolt://localhost:7687"
    echo "  NEO4J_USERNAME=neo4j"
    echo "  NEO4J_PASSWORD=your_password"
    echo ""
    echo "You can copy .env.example to get started:"
    echo "  cp .env.example .env"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Check if Neo4j is running
echo "🔍 Checking Neo4j connection..."
python3 -c "
import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
username = os.getenv('NEO4J_USERNAME', 'neo4j')
password = os.getenv('NEO4J_PASSWORD', 'password')

try:
    driver = GraphDatabase.driver(uri, auth=(username, password))
    driver.verify_connectivity()
    driver.close()
    print('✅ Neo4j is running and accessible')
except Exception as e:
    print(f'❌ Cannot connect to Neo4j: {e}')
    print('')
    print('Please ensure Neo4j is running:')
    print('  - Using Docker: docker run -p 7687:7687 -p 7474:7474 neo4j:5')
    print('  - Or install locally from: https://neo4j.com/download/')
    exit(1)
"

if [ $? -ne 0 ]; then
    exit 1
fi

# Launch Streamlit app
echo ""
echo "🚀 Launching GraphRAG UI..."
echo ""
streamlit run src/presentation/ui/app.py
