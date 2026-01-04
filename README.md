# Databricks Platform Automation

This project automates deployment and configuration tasks for Databricks environments using Azure DevOps pipelines and Python tooling. It is designed to streamline workflows, enforce consistency, and simplify infrastructure management.

## 🚀 Features

- Azure DevOps pipeline integration via YAML

- Automated installation of Python Poetry and dependencies

- Environment setup and configuration

- Code formatting and linting with Black and Flake8

- Modular Python structure for scalability

## 📁 Project Structure

````
DatabricksPlatformAutomation/
├── account/
├── config/
├── core/
├── workspace/
│   ├── __init__.py
│   ├── controllerwrapper.py
│   └── main.py
├── .env
├── pyproject.toml
├── poetry.lock
├── requirements.txt
├── databricks-platform-automation-pipelines.yml
└── README.md
````
## ⚙️ Pipeline Overview

- The pipeline is defined in databricks-platform-automation-pipelines.yml and includes:

- **Install Poetry**: Downloads and installs Poetry

- **Configure Poetry**: Sets environment paths and disables virtualenv creation

- **Install Dependencies**: Installs project dependencies via Poetry

- **Code Quality**: Runs Black and Flake8 for formatting and linting

- **Run Project**: Executes the main Python script with environment arguments

## 🧪 Setup Instructions

1. Clone the repository:
````
git clone https://github.com/your-org/databricks-platform-automation.git
cd databricks-platform-automation
````
2. Install Poetry:
````
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python
````
3. Configure Poetry:
````
poetry config virtualenvs.create false
poetry install
````
4. Run the project:
````
poetry run python workspace/main.py
````
## ✅ Requirements

- Python 3.8+

- Databricks Python SDK

- Azure DevOps service connection

- Databricks workspace access

📌 Notes

- Ensure .env is properly configured with required secrets and environment variables.

- Use the pyproject.toml to manage dependencies and tool configurations.

## 📄 License

This project is licensed under the MIT License.

For questions or contributions, please open an issue or submit a pull request.
