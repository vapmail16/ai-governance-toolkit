# AI Governance Toolkit

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Production-ready AI governance toolkit with executable Python code for enterprise trust and compliance. Companion repository for the book **"Agentic AI Governance with Watsonx"** by Shanmuga Sundara Vignesh Manikam & Vikkas Arun Pareek (BPB Publications).

## 📚 Overview

Every governance concept in this book comes with executable Python code. This repository provides a complete toolkit that you can:

- **Clone** and build chapter by chapter
- **Customize** for your organization's specific needs
- **Deploy** as production-ready AI governance infrastructure

## 🎯 What Makes This Different

- **Governance as Code**: Not just policy — every concept is implementable, testable, and auditable
- **Cross-Platform**: Primary examples use IBM watsonx with comparisons to AWS SageMaker and OpenAI
- **Production-Ready**: From metadata schemas to deployment pipelines with CI/CD gates

## 🏗️ Repository Structure

```
ai-governance-toolkit/
├── governance/                    # Core governance package
│   ├── schema.py                  # Pydantic metadata models
│   ├── registry.py                # Model registry with CRUD operations
│   ├── schema_extensions.py       # Industry-specific extensions
│   ├── risk_engine.py            # [Ch3] Risk scoring
│   ├── compliance.py             # [Ch4] Regulatory mapping
│   ├── ethics.py                 # [Ch5] Ethical validation
│   ├── observability.py          # [Ch6] Monitoring & tracing
│   ├── guardrails.py             # [Ch7] Input/output guards
│   └── deployment.py             # [Ch8] MLflow integration
├── agents/                        # Governed agent implementations
│   ├── governed_agent.py         # [Ch7] LangGraph agent
│   └── multi_agent.py            # [Ch7] CrewAI multi-agent
├── evaluation/                    # Testing and validation
│   ├── red_team.py               # [Ch9] Automated red-teaming
│   └── llm_eval.py               # [Ch9] LLM evaluation
├── dashboards/                    # Streamlit dashboards
│   ├── governance_dash.py        # [Ch1] Main governance dashboard
│   └── monitoring.py             # [Ch6] Real-time monitoring
├── scripts/                       # Utility scripts
│   └── populate_sample_data.py   # Generate sample governance data
├── templates/                     # Document templates
│   ├── audit_report.md           # Audit report template
│   └── model_card.md             # Model documentation
├── config/                        # Configuration files
│   └── governance.yaml           # Governance configuration
├── data/                         # Data and registries
│   └── governance_registry.json  # Model governance records
├── tests/                        # Test suite
│   └── test_schema.py           # Schema validation tests
├── notebooks/                    # Jupyter notebooks
│   └── [Chapter-specific notebooks]
└── pyproject.toml               # Python package configuration
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- pip or conda package manager

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/vapmail16/ai-governance-toolkit.git
   cd ai-governance-toolkit
   ```

2. **Install the package in editable mode**
   ```bash
   pip install -e .
   ```

   Or with development dependencies:
   ```bash
   pip install -e ".[dev]"
   ```

3. **Populate sample data**
   ```bash
   python scripts/populate_sample_data.py
   ```

4. **Launch the governance dashboard**
   ```bash
   streamlit run dashboards/governance_dash.py
   ```

   The dashboard will open in your browser at `http://localhost:8501`

## 📖 Chapter-by-Chapter Guide

### Chapter 1: Enterprise AI Governance Foundations

**What you'll build:**
- Governance metadata schema with Pydantic
- JSON-based model registry
- Streamlit governance dashboard

**Files created:**
- `governance/schema.py` - Core metadata models
- `governance/registry.py` - Registry operations
- `dashboards/governance_dash.py` - Visualization

**Try it:**
```bash
# Create a governance record
python3 << EOF
from governance.schema import GovernanceMetadata, RiskTier
from governance.registry import GovernanceRegistry

model = GovernanceMetadata(
    model_id="my-model-v1",
    model_name="My First Governed Model",
    owner="your.email@company.com",
    business_unit="Data Science",
    risk_tier=RiskTier.MEDIUM,
    description="A test model for learning governance"
)

registry = GovernanceRegistry()
registry.register_model(model)
print(f"✓ Registered {model.model_name}")
EOF

# View in dashboard
streamlit run dashboards/governance_dash.py
```

### Chapter 2: Responsible AI with Watsonx
*Implemented - Fairness monitoring, bias detection, SHAP explanations, and fairness gating*

### Chapter 3: AI Risk and Control Frameworks
*Coming soon - Risk scoring engine, CI/CD governance gates*

### Chapter 4: Regulatory Compliance
*Coming soon - EU AI Act mapping, compliance automation*

### Chapter 5: Ethical Controls
*Coming soon - HITL workflows, ethical validation*

### Chapter 6: AI Observability
*Coming soon - OpenTelemetry tracing, drift detection*

### Chapter 7: Governing Agentic AI
*Coming soon - LangGraph agents, guardrails, multi-agent governance*

### Chapter 8: Enterprise Deployment
*Coming soon - MLflow integration, Docker, promotion pipelines*

### Chapter 9: Future of AI Governance
*Coming soon - Red-teaming, LLM evaluation harness*

### Chapter 10: Practitioner Roadmap
*Coming soon - Complete integration, maturity assessment*

## 🔧 Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=governance --cov=agents --cov-report=html

# Run specific test file
pytest tests/test_schema.py -v
```

### Code Formatting

```bash
# Format code with Black
black .

# Lint with Ruff
ruff check .

# Type checking with mypy
mypy governance/
```

## 🏢 Industry-Specific Extensions

The toolkit includes examples for extending the base governance schema for different industries:

### Financial Services
```python
from governance.schema_extensions import FinancialServicesMetadata

fs_model = FinancialServicesMetadata(
    model_id="credit-model-v1",
    model_name="Credit Scoring Model",
    owner="risk@bank.com",
    business_unit="Consumer Lending",
    risk_tier="critical",
    sr_11_7_classification="Tier 1",  # Financial services specific
    materiality_threshold=1000000.0,
    regulatory_reporting_required=True
)
```

### Healthcare
```python
from governance.schema_extensions import HealthcareMetadata

hc_model = HealthcareMetadata(
    model_id="diagnostic-v1",
    model_name="Diagnostic Assistant",
    owner="dr.smith@hospital.org",
    business_unit="Radiology",
    risk_tier="high",
    clinical_decision_support=True,  # Healthcare specific
    fda_classification="Class II",
    hipaa_compliance_verified=True
)
```

See `governance/schema_extensions.py` for complete examples.

## 📊 Sample Data

The repository includes sample AI models across different risk tiers and business units:

- **Credit Scoring Model** (Critical Risk) - Consumer lending
- **Fraud Detection System** (High Risk) - Risk operations
- **Customer Churn Prediction** (Medium Risk) - Customer success
- **Chatbot Intent Classifier** (Low Risk) - Customer service
- **Product Recommendations** (Medium Risk) - E-commerce
- **Document Classifier** (Low Risk) - IT operations
- **Dynamic Pricing** (High Risk) - Pricing strategy

Run `python scripts/populate_sample_data.py` to generate these examples.

## 🌐 Companion Website

Visit the companion website for:
- Latest code updates and errata
- Community discussions
- Additional resources and references
- Updates as libraries and regulations evolve

**Website:** [https://agentic-ai-governance.lovable.app](https://agentic-ai-governance.lovable.app)

## 📋 Technology Stack

| Category | Technologies |
|----------|-------------|
| **Core** | Python 3.9+, Pydantic 2.0+ |
| **AI Frameworks** | LangChain, LangGraph, CrewAI |
| **Governance** | watsonx.governance, MLflow, SHAP |
| **Observability** | OpenTelemetry, Prometheus, Grafana |
| **Evaluation** | DeepEval, RAGAS |
| **Dashboard** | Streamlit, Pandas, NumPy |
| **Deployment** | Docker, Terraform |

## 🤝 Contributing

This is a companion repository for the book. If you find issues or have suggestions:

1. Check existing issues on GitHub
2. Create a new issue with detailed description
3. For code contributions, fork and submit a PR

## 📄 License

MIT License - see LICENSE file for details

## ✍️ Authors

**Shanmuga Sundara Vignesh Manikam**
- AI Risk Manager Lead at Nationwide Building Society
- Specializes in AI validation, governance frameworks, and ethical controls
- Former Director at Barclays
- Advanced credentials from University of Oxford in AI, Generative AI, Cloud, and MLOps

**Vikkas Arun Pareek**
- [Bio to be added]

## 📚 Citation

If you use this toolkit in your work, please cite:

```
@book{manikam2025agenticai,
  title={Agentic AI Governance with Watsonx: Harnessing Responsible AI Governance Frameworks for Enterprise Trust and Compliance},
  author={Manikam, Shanmuga Sundara Vignesh and Pareek, Vikkas Arun},
  year={2025},
  publisher={BPB Publications}
}
```

## 🆘 Support

- **Book Issues**: Contact BPB Publications
- **Code Issues**: GitHub Issues
- **Questions**: GitHub Discussions
- **Updates**: Register at the companion website

---

**Built with Claude Code** | **Published by BPB Publications** | **© 2025**
