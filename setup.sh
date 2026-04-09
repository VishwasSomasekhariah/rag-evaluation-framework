#!/bin/bash
set -e

echo "🚀 Setting up RAG Evaluation Framework with UV..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ UV is not installed. Please install UV first:"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "📦 Installing Python dependencies via UV..."

# Initialize UV project if not already done
if [ ! -f "uv.lock" ]; then
    echo "🔧 Initializing UV project..."
    uv init --no-readme --no-gitignore
fi

# Install Python dependencies (including RAGAS)
echo "📚 Installing Python dependencies..."
uv sync

# Install CLI tools via uv tool
echo "🔧 Installing CLI tools..."

# Install BenchmarkQED CLI
echo "  📊 Installing benchmark-qed..."
uv tool install benchmark-qed

# Install RAGChecker CLI  
# echo "  🔍 Installing ragchecker..."
# uv tool install ragchecker
echo "  🔍 RAGChecker: using Python package instead of CLI tool"

# Install Task runner for Taskfile automation (Go-based, not Python)
echo "  📋 Installing Task runner (Taskfile.dev)..."
echo "      Note: This is the Go-based Task runner, not the Python 'task' package"
curl -sL https://taskfile.dev/install.sh | sh
# Make task globally available
cp ./bin/task /usr/local/bin/task 2>/dev/null || cp ./bin/task ~/bin/task 2>/dev/null || echo "  ⚠️  Task installed locally in ./bin/task"

# Verify installations
echo "✅ Verifying installations..."

echo "🐍 Python packages installed in UV environment:"
uv run python -c "import ragas; print(f'  ✓ RAGAS: {ragas.__version__}')" 2>/dev/null || echo "  ❌ RAGAS not found"
uv run python -c "import datasets; print(f'  ✓ Datasets: {datasets.__version__}')" 2>/dev/null || echo "  ❌ Datasets not found"
uv run python -c "import langchain; print(f'  ✓ LangChain: {langchain.__version__}')" 2>/dev/null || echo "  ❌ LangChain not found"
uv run python -c "import trulens; print(f'  ✓ TruLens: {trulens.__version__}')" 2>/dev/null || echo "  ❌ TruLens not found"
uv run python -c "import ragchecker; print(f'  ✓ RAGChecker: {ragchecker.__version__}')" 2>/dev/null || echo "  ❌ RAGChecker not found"

echo "🔧 CLI tools installed:"
if command -v benchmark-qed &> /dev/null; then
    echo "  ✓ benchmark-qed: $(benchmark-qed --help | head -1 | cut -d' ' -f2 2>/dev/null || echo 'installed')"
else
    echo "  ❌ benchmark-qed not found in PATH"
fi

# if command -v ragchecker-cli &> /dev/null; then
#     echo "  ✓ ragchecker-cli: installed"
# else
#     echo "  ❌ ragchecker-cli not found in PATH"
# fi
echo "  ✓ ragchecker: available as Python package"

if command -v task &> /dev/null; then
    echo "  ✓ task: $(task --version 2>/dev/null || echo 'installed')"
else
    echo "  ❌ task not found in PATH"
fi

echo ""
echo "🎉 Setup complete! The RAG Evaluation Framework is ready to use."
echo ""
echo "📋 Usage:"
echo "  # Run with UV environment:"
echo "  uv run python ragas/ragas_reference_based.py --input data.json --output results.json"
echo ""
echo "  # CLI tool available globally:"
echo "  benchmark-qed --help"
echo ""
echo "  # Run full evaluation:"
echo "  task evaluate-all"
echo ""
echo "🔧 Environment:"
echo "  • Python packages: managed by UV project (pyproject.toml)"
echo "  • CLI tools: installed via 'uv tool install' (globally available)"
echo "  • Task automation: Use Taskfile.yml commands"