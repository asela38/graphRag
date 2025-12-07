# Getting Started with GraphRAG

This guide will help you set up and run the GraphRAG application in under 10 minutes.

## Prerequisites

- **Python 3.11+** installed
- **Docker** (for Neo4j) or Neo4j installed locally
- **OpenAI API key** (get one at https://platform.openai.com/)
- **Git** (to clone the repository)

## Quick Start (5 minutes)

### Step 1: Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd 103-Claud-AskToCreateGraphRAG

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your credentials
# Required:
#   OPENAI_API_KEY=sk-...
#   NEO4J_PASSWORD=your_password
```

Example `.env` file:
```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-proj-xxxxx
OPENAI_CHAT_MODEL=gpt-4
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=graphrag_password

# Document Processing
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
RETRIEVAL_LIMIT=5
```

### Step 3: Start Neo4j

**Option A: Using Docker** (Recommended)
```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/graphrag_password \
  -v neo4j_data:/data \
  neo4j:5
```

**Option B: Using Docker Compose**
```bash
docker-compose up -d
```

**Option C: Local Installation**
- Download from https://neo4j.com/download/
- Install and start Neo4j Desktop
- Create a new database with password matching your .env

### Step 4: Run the Application

```bash
# One-command launcher (handles everything)
./run.sh
```

The UI will open automatically at `http://localhost:8501`

## Using the Application

### 1. Upload Documents

In the left panel ("Documents"):
1. Click "➕ Add Document"
2. Choose upload type:
   - **PDF File**: Upload a PDF document
   - **Text File**: Upload .txt or .md files
   - **Paste Text**: Copy/paste text directly
3. Click "Process" - the system will:
   - Extract text
   - Split into chunks
   - Generate embeddings
   - Extract entities and relationships
   - Build knowledge graph

### 2. Ask Questions

In the right panel ("Chat"):
1. Type your question in the chat input
2. Press Enter or click Send
3. The system will:
   - Search the knowledge graph (hybrid: vector + keyword + graph)
   - Find relevant chunks and entities
   - Generate an answer using GPT-4
   - Show source attribution

### 3. View Statistics

The left panel shows:
- Number of documents processed
- Number of entities extracted
- Graph statistics

## Example Workflow

```bash
# 1. Start the system
./run.sh

# 2. In the UI, upload a document about Python programming

# 3. Ask questions like:
#    - "What is Python used for?"
#    - "How does Python relate to web development?"
#    - "What are the main features of Python?"

# 4. The system will:
#    - Retrieve relevant chunks from the document
#    - Traverse the knowledge graph for related entities
#    - Generate contextual answers with source attribution
```

## Testing the System

```bash
# Run all tests
./run_tests.sh

# Run only unit tests (fast)
./run_tests.sh unit

# Run with coverage report
./run_tests.sh coverage
```

## Verifying the Installation

### Check Neo4j Connection

```bash
python3 -c "
from neo4j import GraphDatabase
driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'graphrag_password'))
driver.verify_connectivity()
print('✅ Neo4j connected successfully')
driver.close()
"
```

### Check OpenAI API Key

```bash
python3 -c "
from openai import OpenAI
import os
from dotenv import load_dotenv
load_dotenv()
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
response = client.chat.completions.create(
    model='gpt-4',
    messages=[{'role': 'user', 'content': 'Hello'}],
    max_tokens=5
)
print('✅ OpenAI API key valid')
"
```

## Troubleshooting

### "Cannot connect to Neo4j"

**Solution**:
```bash
# Check if Neo4j is running
docker ps | grep neo4j

# If not running, start it
docker start neo4j

# Check logs
docker logs neo4j
```

### "OPENAI_API_KEY not found"

**Solution**:
```bash
# Check if .env file exists
cat .env | grep OPENAI_API_KEY

# If missing, add it
echo "OPENAI_API_KEY=sk-your-key-here" >> .env
```

### "Module not found" errors

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Port conflicts (7474 or 7687 already in use)

**Solution**:
```bash
# Option 1: Stop existing Neo4j instance
docker stop neo4j
docker rm neo4j

# Option 2: Use different ports
# Edit .env:
NEO4J_URI=bolt://localhost:7688
# And modify docker run command accordingly
```

## Advanced Configuration

### Adjusting Chunk Size

Edit `.env`:
```bash
# Smaller chunks = more granular, slower processing
CHUNK_SIZE=500
CHUNK_OVERLAP=100

# Larger chunks = less granular, faster processing
CHUNK_SIZE=2000
CHUNK_OVERLAP=400
```

### Using Different LLM Models

Edit `.env`:
```bash
# For faster, cheaper processing
OPENAI_CHAT_MODEL=gpt-3.5-turbo

# For better quality
OPENAI_CHAT_MODEL=gpt-4-turbo
```

### Adjusting Retrieval Settings

Edit `.env`:
```bash
# Retrieve more context (slower, more comprehensive)
RETRIEVAL_LIMIT=10

# Retrieve less context (faster, more focused)
RETRIEVAL_LIMIT=3
```

## Next Steps

1. **Read the Documentation**:
   - `docs/guides/01_novice_guide.md` - Understanding GraphRAG
   - `docs/guides/02_professional_guide.md` - Technical details
   - `docs/architecture/architecture_overview.md` - System design

2. **Explore the Code**:
   - `src/domain/` - Core business logic
   - `src/infrastructure/` - External integrations
   - `src/application/` - Application services

3. **Run Tests**:
   ```bash
   ./run_tests.sh coverage
   ```

4. **Customize**:
   - Add custom entity types in `src/domain/enums/types.py`
   - Modify UI in `src/presentation/ui/app.py`
   - Add new document loaders in `src/infrastructure/document_loaders/`

## Getting Help

- **Documentation**: Check `docs/` directory
- **FAQ**: `docs/guides/04_faq.md`
- **Architecture**: `docs/architecture/`
- **Issues**: Create an issue on GitHub

## Performance Tips

1. **Use GPU for Neo4j** (if available):
   - Significantly speeds up vector search
   - Requires Neo4j Enterprise

2. **Batch Document Processing**:
   - Upload multiple documents at once
   - Processing happens in parallel internally

3. **Tune Chunk Size**:
   - Start with default (1000 chars)
   - Experiment based on your use case
   - Technical docs: larger chunks
   - News articles: smaller chunks

4. **Monitor Neo4j**:
   - Access Neo4j Browser at `http://localhost:7474`
   - Check query performance
   - View graph visualization

## System Requirements

### Minimum
- **CPU**: 2 cores
- **RAM**: 4 GB
- **Storage**: 10 GB
- **Network**: Internet connection for OpenAI API

### Recommended
- **CPU**: 4+ cores
- **RAM**: 8 GB
- **Storage**: 50 GB SSD
- **GPU**: Optional (for Neo4j Enterprise vector search)

## Cost Estimation

**OpenAI API Costs** (approximate):
- **Embeddings**: ~$0.02 per 100,000 tokens
- **GPT-4**: ~$0.03 per 1K tokens (input) + $0.06 per 1K tokens (output)

**Example**:
- Processing a 100-page PDF (~50,000 words):
  - Embeddings: ~$0.13
  - Entity extraction: ~$1.50
  - Total: **~$1.63**

- Asking 10 questions:
  - ~$0.30-$0.50 depending on context

**Neo4j**: Free (Community Edition) or paid (Enterprise)

**Total Monthly Cost** (moderate use):
- ~$20-50 for OpenAI API
- $0 for Neo4j Community Edition

---

**You're all set!** 🎉

Run `./run.sh` and start exploring GraphRAG!
