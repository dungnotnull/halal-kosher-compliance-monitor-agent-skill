"""
Halal-Kosher Compliance Monitor - Setup Configuration
Production-grade flexible agent system for Halal & Kosher food certification compliance analysis
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8')

# Read requirements from requirements.txt
requirements = []
requirements_file = this_directory / "requirements.txt"
if requirements_file.exists():
    with open(requirements_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if line and not line.startswith('#') and not line.startswith('====='):
                # Remove version specifiers for optional dependencies
                if ';' in line:
                    line = line.split(';')[0].strip()
                if line and not line.startswith('typing-extensions'):
                    requirements.append(line)

setup(
    name="halal-kosher-compliance-monitor",
    version="2.0.0",
    author="halal-kosher-compliance-monitor",
    author_email="contact@example.com",
    description="Production-grade Halal & Kosher food certification compliance analysis agent system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/halal-kosher-compliance-monitor",
    project_urls={
        "Bug Reports": "https://github.com/your-org/halal-kosher-compliance-monitor/issues",
        "Source": "https://github.com/your-org/halal-kosher-compliance-monitor",
        "Documentation": "https://github.com/your-org/halal-kosher-compliance-monitor/wiki",
    },

    packages=find_packages(exclude=['tests', 'tests.*', 'docs', 'examples']),

    python_requires='>=3.11',
    install_requires=requirements,

    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-asyncio>=0.21.0',
            'pytest-cov>=4.1.0',
            'black>=23.7.0',
            'flake8>=6.1.0',
            'mypy>=1.5.0',
            'isort>=5.12.0',
        ],
        'redis': [
            'redis>=5.0.0',
        ],
        'analytics': [
            'pandas>=2.0.0',
            'matplotlib>=3.7.0',
        ],
    },

    entry_points={
        'console_scripts': [
            'hkcm=halal_kosher_compliance_monitor.__main__:main',
            'halal-kosher-compliance-monitor=halal_kosher_compliance_monitor.__main__:main',
        ],
    },

    classifiers=[
        # Development Status
        "Development Status :: 5 - Production/Stable",

        # Intended Audience
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Intended Audience :: System Administrators",

        # Topic
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Office/Business :: Financial",
        "Topic :: System :: Monitoring",

        # License
        "License :: OSI Approved :: MIT License",

        # Programming Language
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3 :: Only",

        # Operating System
        "Operating System :: OS Independent",

        # Framework
        "Framework :: AsyncIO",
        "Framework :: Pydantic",

        # Typing
        "Typing :: Typed",
    ],

    keywords="halal kosher compliance food certification agent system ai analysis",

    # Package data
    include_package_data=True,
    package_data={
        'halal_kosher_compliance_monitor': [
            'config/*.json',
            'assets/*',
            'references/*',
        ],
    },

    # Zip safe
    zip_safe=False,
)
