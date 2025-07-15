# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python SDK for [Postiz](https://postiz.com), a Buffer replacement for scheduling and managing social media posts. The project uses modern Python tooling and follows strict code quality standards.

**Current Status**: Early development phase - the SDK architecture is documented but core functionality is not yet implemented.

## Development Commands

### Core Commands
```bash
# Install development dependencies
uv sync --dev

# Run tests with coverage
poe test

# Run linting (pre-commit hooks)
poe lint

# Generate documentation
poe docs

# Type checking
mypy src/

# Format and lint code
ruff check src/ tests/
ruff format src/ tests/
```

### Testing
```bash
# Run all tests
pytest

# Run tests with coverage details
coverage run -m pytest
coverage report
coverage xml

# Run tests in parallel
pytest -n auto

# Run specific test categories
pytest tests/test_models.py -v          # Model validation tests
pytest tests/test_settings.py -v        # Configuration tests
pytest tests/test_integration.py -v     # End-to-end tests
pytest tests/test_edge_cases.py -v      # Edge case and boundary tests
pytest tests/test_lazy_loading.py -v    # Package initialization tests
```

### Docker Development
```bash
# Build development container
docker-compose build

# Run development environment
docker-compose up -d

# Access container shell
docker-compose exec postiz-dev bash
```

## Code Architecture

### Project Structure
```
src/postiz/           # Main SDK package
├── __init__.py       # Package entry point (currently minimal)
├── client.py         # HTTP client implementation (planned)
├── models/           # Pydantic models for API data structures (planned)
├── exceptions.py     # Custom exceptions (planned)
└── settings.py       # Configuration management (planned)
```

### Key Dependencies
- **Pydantic v2**: Data validation and settings management
- **HTTPX**: HTTP client for API requests (planned)
- **Pydantic Settings**: Environment-based configuration

### Planned SDK Features
- Full type safety with Pydantic models
- Snake_case Python interface that converts to camelCase for API
- Environment variable configuration
- Support for all major social media platforms
- File upload functionality
- Context manager support
- Custom HTTP client support
- Comprehensive error handling

## Code Quality Standards

### Ruff Configuration
- Line length: 100 characters
- Target: Python 3.11+
- Extensive rule set including: A, ASYNC, B, C4, D, DTZ, E, F, etc.
- Auto-fix enabled

### MyPy Configuration
- Strict type checking enabled
- Missing imports ignored (for development)
- Pretty output with column numbers and error codes

### Testing Standards
- Pytest with extensive configuration
- Coverage reporting required
- Doctest modules enabled
- JUnit XML output for CI
- Fail-fast and failed-first execution

### Test Structure
```
tests/
├── conftest.py              # Shared fixtures and configuration
├── test_import.py           # Basic import tests
├── test_models.py           # Model validation and serialization tests
├── test_settings.py         # Configuration and environment tests
├── test_integration.py      # End-to-end workflow tests
├── test_edge_cases.py       # Edge cases and boundary conditions
└── test_lazy_loading.py     # Package initialization and lazy loading
```

**Test Categories:**
- **Model Tests**: Pydantic model validation, serialization, provider settings
- **Settings Tests**: Environment variables, configuration validation
- **Integration Tests**: Complete workflows, real-world scenarios
- **Edge Cases**: Boundary conditions, error handling, malformed data
- **Lazy Loading**: Package initialization, import patterns

## Environment Variables

Expected configuration variables:
```env
POSTIZ_API_KEY=your-api-key
POSTIZ_BASE_URL=https://api.postiz.com
POSTIZ_TIMEOUT=30
POSTIZ_MAX_RETRIES=3
POSTIZ_VERIFY_SSL=true
```

## Development Workflow

1. **Setup**: Use `uv sync --dev` to install dependencies
2. **Testing**: Run `poe test` before committing
3. **Linting**: Use `poe lint` to run pre-commit hooks
4. **Type Checking**: Run `mypy src/` to verify types
5. **Documentation**: Use `poe docs` to generate API docs

## Implementation Notes

- The SDK is designed to be Pythonic with snake_case conventions
- Automatic conversion between snake_case and camelCase for API compatibility
- Context manager support for resource management
- Lazy loading of models for performance
- MCP (Model Context Protocol) server compatibility
- Comprehensive error handling with custom exceptions

## Platform Support

The SDK will support all major social media platforms including:
- X (Twitter), Reddit, Instagram, LinkedIn, YouTube
- TikTok, Pinterest, Discord, Slack, Dribbble
- Facebook, Threads, Mastodon, Bluesky, and more