"""
Tests for Chapter 2 platform integration adapters.
"""

from governance.platforms.azure_rai import retrieve_azure_rai_scorecard
from governance.platforms.clarify_fairness import run_clarify_pre_training_bias
from governance.platforms.watsonx_fairness import configure_watsonx_fairness_monitor
from governance.schema import GovernanceMetadata, RiskTier


def _metadata() -> GovernanceMetadata:
    return GovernanceMetadata(
        model_id="platform-test-model",
        model_name="Platform Test Model",
        owner="owner@company.com",
        business_unit="Lending",
        risk_tier=RiskTier.HIGH,
    )


class _FakeFairnessMonitoring:
    def __init__(self) -> None:
        self.last_config = None

    def enable(self, **kwargs) -> None:  # noqa: ANN003
        self.last_config = kwargs


class _FakeSubscription:
    def __init__(self) -> None:
        self.fairness_monitoring = _FakeFairnessMonitoring()


class _FakeSubscriptionsAPI:
    def __init__(self, subscription: _FakeSubscription) -> None:
        self.subscription = subscription

    def get(self, subscription_id: str) -> _FakeSubscription:  # noqa: ARG002
        return self.subscription


class _FakeWatsonxClient:
    def __init__(self, subscription: _FakeSubscription) -> None:
        self.subscriptions = _FakeSubscriptionsAPI(subscription)


def test_configure_watsonx_fairness_monitor_updates_audit_trail() -> None:
    metadata = _metadata()
    subscription = _FakeSubscription()
    client = _FakeWatsonxClient(subscription)

    configured_subscription = configure_watsonx_fairness_monitor(
        wos_url="https://example.com",
        wos_id="instance-id",
        subscription_id="sub-123",
        metadata=metadata,
        client=client,
    )

    assert configured_subscription is subscription
    assert subscription.fairness_monitoring.last_config["enabled"] is True
    assert any(
        "watsonx.governance fairness monitor configured" in entry
        for entry in metadata.audit_trail
    )


class _FakeClarifyProcessor:
    def __init__(self) -> None:
        self.called = False
        self.data_config = None
        self.bias_config = None

    def run_pre_training_bias(self, data_config, bias_config) -> None:  # noqa: ANN001
        self.called = True
        self.data_config = data_config
        self.bias_config = bias_config


def test_run_clarify_pre_training_bias_with_injected_processor() -> None:
    metadata = _metadata()
    processor = _FakeClarifyProcessor()

    result = run_clarify_pre_training_bias(
        role="arn:aws:iam::123:role/SageMakerRole",
        s3_input="s3://bucket/input.csv",
        s3_output="s3://bucket/output/",
        metadata=metadata,
        processor=processor,
    )

    assert processor.called is True
    assert result["s3_output"] == "s3://bucket/output/"
    assert any("SageMaker Clarify pre-training bias" in entry for entry in metadata.audit_trail)


class _FakeJob:
    status = "Completed"
    outputs = {"responsible_ai_insights": "azure://rai/artifact"}


class _FakeJobsAPI:
    def get(self, job_name: str) -> _FakeJob:  # noqa: ARG002
        return _FakeJob()


class _FakeAzureClient:
    jobs = _FakeJobsAPI()


def test_retrieve_azure_rai_scorecard_with_injected_client() -> None:
    metadata = _metadata()
    client = _FakeAzureClient()

    result = retrieve_azure_rai_scorecard(
        subscription_id="sub-123",
        resource_group="rg",
        workspace_name="ws",
        job_name="job-001",
        metadata=metadata,
        ml_client=client,
    )

    assert result["job_name"] == "job-001"
    assert result["job_status"] == "Completed"
    assert result["rai_output"] == "azure://rai/artifact"
    assert any("Azure AI Foundry RAI scorecard: job=job-001" in entry for entry in metadata.audit_trail)
