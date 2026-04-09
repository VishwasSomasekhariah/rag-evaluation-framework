# RAG Evaluation Framework

A comprehensive, modular framework for evaluating Retrieval-Augmented Generation (RAG) systems using multiple evaluation methodologies.

## Architecture

This framework integrates four leading RAG evaluation tools:

- **RAGAS** - Python SDK for comprehensive RAG metrics (reference-based & reference-free)
- **BenchmarkQED** - CLI tool for LLM-based comparative evaluation
- **RAGChecker** - CLI tool for factual verification and hallucination detection
- **TruLens** - Framework for tracking and evaluating LLM app quality with feedback functions

## Quick Setup with UV

The framework uses **UV** (ultra-fast Python package manager) to manage dependencies and coordinate between Python packages and CLI tools.

### Prerequisites

1. **Install UV**:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Install Task** (for automation):
   ```bash
   # macOS
   brew install go-task/tap/go-task

   # Linux
   sh -c "$(curl --location https://taskfile.dev/install.sh)" -- -d -b ~/.local/bin
   ```

### Setup

```bash
# Clone the repository
git clone https://github.com/VishwasSomasekhariah/rag-evaluation-framework.git
cd rag-evaluation-framework

# Run the automated setup
./setup.sh
```

This will:
- Initialize UV project with Python dependencies (RAGAS, LangChain, TruLens, etc.)
- Install CLI tools globally via `uv tool install`
- Verify all installations

### Manual Setup (Alternative)

```bash
# Install Python dependencies in UV environment
uv sync

# Install CLI tools globally
uv tool install benchmark-qed
uv tool install ragchecker
```

## Usage

### Using Task Automation (Recommended)

```bash
# Run all evaluations
task evaluate-all

# Run specific evaluation types
task evaluate-reference-based
task evaluate-reference-free

# Run individual frameworks
task evaluate-ragas
task evaluate-benchmark-qed
task evaluate-rag-checker
task evaluate-trulens

# Setup and validation
task setup-environment
task validate-data
```

### Direct Script Usage

```bash
# RAGAS (uses UV environment)
uv run python ragas/ragas_reference_based.py --input data.json --output results.json

# BenchmarkQED (uses global CLI)
uv run python benchmark-qed/benchmark_qed_reference_based.py --input data.json --output results.json

# RAGChecker (uses global CLI)
uv run python rag-checker/rag_checker_reference_based.py --input data.json --output results.json

# TruLens
uv run python trulens/trulens_reference_based.py --input data.json --output results.json
```

## Project Structure

```
rag-evaluation-framework/
├── pyproject.toml           # UV project configuration
├── setup.sh                 # Automated setup script
├── Taskfile.yml             # Main task automation
│
├── ragas/                   # RAGAS Python SDK integration
│   ├── Taskfile.yml
│   ├── ragas_reference_based.py
│   └── ragas_reference_free.py
│
├── benchmark-qed/           # BenchmarkQED CLI integration
│   ├── Taskfile.yml
│   ├── benchmark_qed_reference_based.py
│   └── benchmark_qed_reference_free.py
│
├── rag-checker/             # RAGChecker CLI integration
│   ├── Taskfile.yml
│   ├── rag_checker_reference_based.py
│   └── rag_checker_reference_free.py
│
├── trulens/                 # TruLens integration
│   ├── Taskfile.yml
│   ├── trulens_reference_based.py
│   └── trulens_reference_free.py
│
├── custom-comprehensive/    # Custom evaluation logic
│   ├── agentic_rag_evaluator.py
│   ├── custom_reference_based.py
│   ├── custom_reference_free.py
│   └── combine_custom_results.py
│
├── scripts/                 # Utility and aggregation scripts
│   ├── aggregate_results.py
│   ├── single_metric_analysis.py
│   └── framework_comparison.py
│
├── data/                    # Input data
└── results/                 # Output results
```

## How UV Integration Works

### Python Dependencies (RAGAS, TruLens)
- **Managed by**: UV project (`pyproject.toml`)
- **Environment**: Isolated UV virtual environment
- **Usage**: `uv run python script.py`
- **Dependencies**: RAGAS, TruLens, LangChain, OpenAI, Transformers, etc.

### CLI Tools (BenchmarkQED, RAGChecker)
- **Managed by**: `uv tool install`
- **Environment**: Global UV tool environment
- **Usage**: Direct CLI commands (`benchmark-qed`, `ragchecker-cli`)
- **Integration**: Python wrappers call CLI tools via subprocess

### Benefits of This Approach

1. **Single Environment**: One UV project manages everything
2. **No Version Conflicts**: Isolated environments for different tool types
3. **Easy Setup**: `./setup.sh` handles everything
4. **Reproducible**: `uv.lock` ensures consistent environments
5. **Fast**: UV's Rust-based implementation is much faster than pip

## Evaluation Types

### Reference-Based Evaluation
Uses retrieved contexts/raw results as ground truth:
- **RAGAS**: Context relevancy, answer correctness, faithfulness
- **BenchmarkQED**: Reference-based scoring with LLM judges
- **RAGChecker**: Factual verification against retrieved context
- **TruLens**: Groundedness and context relevance feedback

### Reference-Free Evaluation
Analyzes AI responses without ground truth:
- **RAGAS**: Answer relevancy, coherence, consistency
- **BenchmarkQED**: Response quality metrics
- **RAGChecker**: Hallucination and self-consistency detection
- **TruLens**: Answer relevance and coherence feedback

## Environment Variables

```bash
# Required
export OPENAI_API_KEY="your-openai-api-key"

# Optional (tool-specific)
export ANTHROPIC_API_KEY="your-anthropic-key"  # If using Claude
```

## Sample Test Application

The evaluation data in this framework was generated using [HelloWorldApp](https://github.com/VishwasSomasekhariah/HelloWorldApp), a C# application designed specifically for testing RAG systems that use tree-sitters and LSP servers. It serves as a controlled benchmark target with well-defined architecture and known ground truth.

## Input Data Format

The framework expects JSON data from comparative analysis:

```json
{
  "results": [
    {
      "query_id": "T001",
      "user_query": "Your question here",
      "vector_ai_response": "Response from vector approach",
      "cpg_ai_response": "Response from CPG approach",
      "comprehensive_ai_response": "Response from comprehensive approach",
      "vector_raw_results_json": "[{\"content\": \"context1\"}, ...]",
      "cpg_raw_results_json": "[{\"content\": \"context2\"}, ...]",
      "hybrid_raw_results_json": "[{\"content\": \"context3\"}, ...]"
    }
  ]
}
```

## Key Features

- **True Tool Integration**: Uses actual RAGAS SDK, BenchmarkQED CLI, RAGChecker CLI, and TruLens
- **Comprehensive Metrics**: 15+ evaluation metrics across different methodologies
- **UV-Powered**: Fast, reliable dependency management
- **Task Automation**: Complete workflow orchestration with Taskfile
- **Cross-Framework Analysis**: Compare results across different evaluation approaches
- **Detailed Reporting**: Rich output with statistical analysis and insights

## Troubleshooting

### UV Issues
```bash
# Reinstall UV environment
uv sync --reinstall

# Check UV tool installations
uv tool list
```

### CLI Tool Issues
```bash
# Reinstall CLI tools
uv tool uninstall benchmark-qed
uv tool install benchmark-qed

# Check CLI availability
which benchmark-qed
which ragchecker-cli
```

### Python Dependencies
```bash
# Validate RAGAS installation
uv run python -c "import ragas; print(f'RAGAS: {ragas.__version__}')"

# Check all dependencies
uv run python -c "import ragas, datasets, langchain, openai; print('All imports successful')"
```

## Resources

- [UV Documentation](https://github.com/astral-sh/uv)
- [RAGAS Documentation](https://docs.ragas.io/)
- [TruLens Documentation](https://www.trulens.org/)
- [Task Documentation](https://taskfile.dev/)
- [BenchmarkQED](https://github.com/microsoft/benchmark-qed)
- [RAGChecker](https://github.com/amazon-science/RAGChecker)
- [HelloWorldApp](https://github.com/VishwasSomasekhariah/HelloWorldApp) — sample test application used for benchmarking
