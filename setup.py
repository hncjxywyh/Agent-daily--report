from setuptools import setup, find_packages

setup(
    name="daily-report-agent",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "gitpython>=3.1.0",
        "jinja2>=3.1.0",
        "pyyaml>=6.0",
        "httpx>=0.24.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "daily-report=src.cli:main",
        ],
    },
    author="Your Name",
    description="A CLI tool for generating daily reports from Git history",
    python_requires=">=3.8",
)
