# Contributing to RAG Conversational Agent

Thank you for your interest in contributing! We welcome all kinds of contributions, from bug reports to feature requests to code improvements.

## How to Contribute

### 1. **Report Bugs**
If you find a bug, please open an issue on GitHub with:
- A clear title and description
- Steps to reproduce the issue
- Expected vs. actual behavior
- Your environment (Python version, OS, etc.)

### 2. **Request Features**
Have an idea? Open an issue with:
- A clear description of the feature
- Why you think it would be useful
- Any examples of similar features in other projects

### 3. **Submit Code Changes**

#### Setup Development Environment
```bash
# Clone the repository
git clone https://github.com/rushi-12320/RAG-Conversational-Agent.git
cd RAG-Conversational-Agent

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development tools
```

#### Making Changes
1. Create a new branch: `git checkout -b feature/your-feature-name`
2. Make your changes and test them
3. Commit with clear messages: `git commit -m "Add feature: description"`
4. Push to your fork: `git push origin feature/your-feature-name`
5. Open a Pull Request with a clear description

### 4. **Code Standards**
- Follow PEP 8 style guidelines
- Add docstrings to functions
- Include type hints where possible
- Write tests for new features
- Keep commits atomic and meaningful

### 5. **Testing**
Run tests before submitting a pull request:
```bash
python -m pytest test_acceptance.py -v
```

## Development Tools
- **Code Formatting**: `black`
- **Linting**: `pylint` or `flake8`
- **Type Checking**: `mypy`

## Questions?
Feel free to open a discussion issue or reach out to the maintainers!

Thank you for helping improve this project! 🙌
