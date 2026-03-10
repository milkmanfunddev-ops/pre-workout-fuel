# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python project named "pre-workout-fuel". The repository is currently in its initial setup phase.

## Development Environment

- **Python Version**: 3.9 (based on existing .venv)
- **Virtual Environment**: `.venv/` directory exists for dependency isolation

## Common Commands

### Environment Setup
```bash
# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
.venv\Scripts\activate     # On Windows

# Install dependencies (once requirements.txt exists)
pip install -r requirements.txt

# Install development dependencies (once requirements-dev.txt exists)
pip install -r requirements-dev.txt
```

### Testing
```bash
# Run all tests (once test framework is configured)
pytest

# Run specific test file
pytest tests/test_filename.py

# Run with coverage
pytest --cov=src tests/
```

### Linting and Formatting
```bash
# Format code (if using black)
black .

# Lint code (if using flake8)
flake8 src/ tests/

# Type checking (if using mypy)
mypy src/
```

## Architecture Notes

This section will be expanded once the codebase structure is established.
