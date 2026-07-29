# Contributing to halal-kosher-compliance-monitor

Thank you for your interest in contributing to the Halal/Kosher Food Standard Compliance Monitor skill! This document provides guidelines for contributing.

## Development Setup

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Run tests: `python tools/test_knowledge_updater.py && python tools/run_test_scenarios.py`

## Code Standards

- All code must pass existing validation tests
- New features require corresponding test scenarios
- Follow the project's 8-File Contract (see SKILL-STANDARD.md)
- Use clear, descriptive variable names in CamelCase
- Add professional, concise comments in English
- No emojis in code, comments, or documentation

## Submitting Contributions

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Ensure all tests pass
5. Submit a pull request with clear description

## Knowledge Base Contributions

To add academic references:
1. Use `tools/knowledge_updater.py --dry-run` to preview changes
2. Verify formatting matches existing entries
3. Include DOI/URL, authors, venue, year, and key findings
4. Tag with appropriate Tier (1-4) based on evidence hierarchy

## Testing

All contributions must:
- Pass `tools/validate_project.py`
- Pass `tools/test_knowledge_updater.py`
- Pass `tools/run_test_scenarios.py`
- Include test scenarios for new features

## Questions or Issues?

Please open an issue on the repository with:
- Clear description of the problem or suggestion
- Steps to reproduce (for bugs)
- Expected vs actual behavior
- Environment details

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
