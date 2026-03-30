"""
AWS SageMaker Clarify pre-training bias helper.
"""

from __future__ import annotations

from typing import Any, Dict

from governance.schema import GovernanceMetadata


def run_clarify_pre_training_bias(
    role: str,
    s3_input: str,
    s3_output: str,
    metadata: GovernanceMetadata,
    processor: Any | None = None,
) -> Dict[str, Any]:
    """
    Run SageMaker Clarify pre-training bias analysis.
    """
    if processor is None:
        from sagemaker.clarify import BiasConfig, DataConfig, SageMakerClarifyProcessor

        processor = SageMakerClarifyProcessor(
            role=role, instance_count=1, instance_type="ml.m5.xlarge"
        )
        bias_config: Any = BiasConfig(
            label_values_or_threshold=[1],
            facet_name="gender",
            facet_values_or_threshold=[0],
            group_name="age_band",
        )
        data_config: Any = DataConfig(
            s3_data_input_path=s3_input,
            s3_output_path=s3_output,
            label="loan_approved",
            dataset_type="text/csv",
        )
    else:
        # Test-friendly payloads when a fake processor is injected.
        bias_config = {
            "label_values_or_threshold": [1],
            "facet_name": "gender",
            "facet_values_or_threshold": [0],
            "group_name": "age_band",
        }
        data_config = {
            "s3_data_input_path": s3_input,
            "s3_output_path": s3_output,
            "label": "loan_approved",
            "dataset_type": "text/csv",
        }

    processor.run_pre_training_bias(data_config=data_config, bias_config=bias_config)
    metadata.add_audit_entry(f"SageMaker Clarify pre-training bias: {s3_output}")

    return {"s3_input": s3_input, "s3_output": s3_output}
