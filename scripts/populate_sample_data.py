"""
Populate Sample Governance Data

This script creates sample governance metadata records to demonstrate
the toolkit functionality. Run this to populate the registry with
example AI models across different business units and risk tiers.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from governance.schema import GovernanceMetadata, RiskTier, ApprovalStatus
from governance.registry import GovernanceRegistry


def populate_sample_data():
    """Create and register sample AI models."""

    registry = GovernanceRegistry()

    # Sample Model 1: Credit Scoring Model (Critical Risk)
    credit_model = GovernanceMetadata(
        model_id="credit-scoring-v2.1",
        model_name="Consumer Credit Scoring Model",
        owner="sarah.johnson@company.com",
        business_unit="Consumer Lending",
        risk_tier=RiskTier.CRITICAL,
        description="Machine learning model for automated consumer credit decisions. "
                    "Uses gradient boosting with 47 features including credit history, "
                    "income, and debt-to-income ratio.",
        compliance_tags=["EU_AI_ACT_HIGH", "FAIR_LENDING", "ECOA", "SR_11_7"],
        regulatory_domain="credit_scoring",
        training_data_sources=["historical_lending_book_v4"],
        human_oversight_required=True,
        monitoring_plan_documented=True,
        held_out_accuracy=0.91,
        fairness_results={"demographic_parity_ratio": 0.93},
        implemented_controls=[
            "risk_register",
            "periodic_risk_review",
            "data_lineage",
            "bias_evaluation",
            "accuracy_evaluation",
            "robustness_testing",
        ],
        available_evidence=[
            "risk_assessment_report",
            "review_log",
            "data_sheet",
            "bias_report",
            "evaluation_report",
            "security_assessment",
        ],
    )
    credit_model.add_audit_entry("Initial model development completed")
    credit_model.add_audit_entry("Fairness audit passed - no discriminatory bias detected")
    credit_model.submit_for_review(credit_model.owner)
    credit_model.approve("Risk Management Committee")

    try:
        registry.register_model(credit_model)
        print(f"✓ Registered: {credit_model.model_name}")
    except ValueError as e:
        print(f"  Model already exists: {credit_model.model_id}")

    # Sample Model 2: Fraud Detection (High Risk)
    fraud_model = GovernanceMetadata(
        model_id="fraud-detection-v1.3",
        model_name="Real-time Fraud Detection System",
        owner="michael.chen@company.com",
        business_unit="Risk Operations",
        risk_tier=RiskTier.HIGH,
        description="Real-time transaction fraud detection using ensemble methods. "
                    "Processes 50K+ transactions per second with sub-100ms latency.",
        compliance_tags=["PCI_DSS", "GDPR"],
        training_data_sources=["transactions_archive_curated"],
        human_oversight_required=True,
        fairness_results={"review_status": "complete"},
    )
    fraud_model.add_audit_entry("Model training completed on 6 months historical data")
    fraud_model.add_audit_entry("A/B testing showed 23% improvement in fraud detection")
    fraud_model.submit_for_review(fraud_model.owner)
    fraud_model.approve("Security Operations Lead")

    try:
        registry.register_model(fraud_model)
        print(f"✓ Registered: {fraud_model.model_name}")
    except ValueError:
        print(f"  Model already exists: {fraud_model.model_id}")

    # Sample Model 3: Customer Churn Prediction (Medium Risk)
    churn_model = GovernanceMetadata(
        model_id="churn-prediction-v1.0",
        model_name="Customer Churn Prediction",
        owner="emily.rodriguez@company.com",
        business_unit="Customer Success",
        risk_tier=RiskTier.MEDIUM,
        approval_status=ApprovalStatus.UNDER_REVIEW,
        description="Predicts likelihood of customer churn in next 90 days. "
                    "Used to prioritize retention campaigns and customer outreach.",
        compliance_tags=["GDPR", "CCPA"],
        training_data_sources=["crm_interactions_v2"],
    )
    churn_model.add_audit_entry("Model developed using 2 years of customer interaction data")
    churn_model.add_audit_entry("Privacy review requested - pending approval")

    try:
        registry.register_model(churn_model)
        print(f"✓ Registered: {churn_model.model_name}")
    except ValueError:
        print(f"  Model already exists: {churn_model.model_id}")

    # Sample Model 4: Chatbot Intent Classification (Low Risk)
    chatbot_model = GovernanceMetadata(
        model_id="chatbot-intent-v2.0",
        model_name="Customer Service Chatbot Intent Classifier",
        owner="david.kim@company.com",
        business_unit="Customer Service",
        risk_tier=RiskTier.LOW,
        description="Classifies customer service inquiries into 25 intent categories. "
                    "Routes conversations to appropriate teams or provides automated responses.",
        compliance_tags=["GDPR"],
        training_data_sources=["intent_logs_redacted"],
    )
    chatbot_model.add_audit_entry("Intent classification accuracy: 94.2%")
    chatbot_model.submit_for_review(chatbot_model.owner)
    chatbot_model.approve("Customer Service Director")

    try:
        registry.register_model(chatbot_model)
        print(f"✓ Registered: {chatbot_model.model_name}")
    except ValueError:
        print(f"  Model already exists: {chatbot_model.model_id}")

    # Sample Model 5: Recommendation Engine (Medium Risk)
    recommendation_model = GovernanceMetadata(
        model_id="product-recommendations-v3.2",
        model_name="Product Recommendation Engine",
        owner="lisa.martinez@company.com",
        business_unit="E-commerce",
        risk_tier=RiskTier.MEDIUM,
        description="Collaborative filtering and content-based recommendation system. "
                    "Personalizes product suggestions based on browsing and purchase history.",
        compliance_tags=["GDPR", "CCPA"],
        training_data_sources=["purchase_behavior_aggregate"],
    )
    recommendation_model.add_audit_entry("A/B test results: 18% increase in conversion rate")
    recommendation_model.add_audit_entry("Bias audit: No significant demographic skew detected")
    recommendation_model.submit_for_review(recommendation_model.owner)
    recommendation_model.approve("E-commerce Product Lead")

    try:
        registry.register_model(recommendation_model)
        print(f"✓ Registered: {recommendation_model.model_name}")
    except ValueError:
        print(f"  Model already exists: {recommendation_model.model_id}")

    # Sample Model 6: Document Classification (Low Risk)
    doc_classifier = GovernanceMetadata(
        model_id="doc-classifier-v1.1",
        model_name="Internal Document Classification System",
        owner="james.taylor@company.com",
        business_unit="IT Operations",
        risk_tier=RiskTier.LOW,
        approval_status=ApprovalStatus.PENDING,
        description="Automatically classifies and tags internal documents for knowledge management. "
                    "Supports 50+ document categories.",
        compliance_tags=[],
        training_data_sources=["internal_docs_snapshot"],
    )
    doc_classifier.add_audit_entry("Model training completed")
    doc_classifier.add_audit_entry("Awaiting governance review before deployment")

    try:
        registry.register_model(doc_classifier)
        print(f"✓ Registered: {doc_classifier.model_name}")
    except ValueError:
        print(f"  Model already exists: {doc_classifier.model_id}")

    # Sample Model 7: Pricing Optimization (High Risk)
    pricing_model = GovernanceMetadata(
        model_id="dynamic-pricing-v1.5",
        model_name="Dynamic Pricing Optimization",
        owner="robert.anderson@company.com",
        business_unit="Pricing Strategy",
        risk_tier=RiskTier.HIGH,
        description="Real-time pricing optimization based on demand, inventory, and competitor pricing. "
                    "Adjusts prices dynamically to maximize revenue.",
        compliance_tags=["FAIR_PRICING", "CONSUMER_PROTECTION"],
        training_data_sources=["pricing_signals_lab"],
        human_oversight_required=True,
    )
    pricing_model.add_audit_entry("Initial model review completed")
    pricing_model.submit_for_review(pricing_model.owner)
    pricing_model.reject("Ethics Review Board",
                        "Insufficient fairness controls - potential for discriminatory pricing")

    try:
        registry.register_model(pricing_model)
        print(f"✓ Registered: {pricing_model.model_name}")
    except ValueError:
        print(f"  Model already exists: {pricing_model.model_id}")

    # Print summary
    print("\n" + "="*60)
    print("Sample Data Population Complete")
    print("="*60)

    stats = registry.get_stats()
    print(f"\nTotal Models: {stats['total_models']}")
    print(f"Pending Reviews: {stats['pending_reviews']}")
    print(f"High/Critical Risk: {stats['high_risk_count']}")
    print(f"\nRisk Distribution: {stats['risk_distribution']}")
    print(f"Approval Distribution: {stats['approval_distribution']}")
    print(f"\nBusiness Units: {list(stats['business_unit_distribution'].keys())}")


if __name__ == "__main__":
    populate_sample_data()
