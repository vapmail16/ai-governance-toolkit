"""watsonx.governance compliance adapter (Chapter 4).

Reads a model's custom facts from IBM watsonx.governance AI Factsheets and
returns the control and evidence identifiers the compliance engine expects.
The facts follow the same path as every other platform in the toolkit:

    watsonx facts -> GovernanceMetadata  (governance.adapters.mappings)
                  -> controls, evidence  (governance.compliance.metadata_bridge)

The adapter takes a facts source, a callable that returns the facts for a
model id. ``factsheet_facts_source`` builds one from an
``ibm_aigov_facts_client.AIGovFactsClient``; tests pass a plain function, so
the adapter runs without an IBM Cloud account.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Optional, Set, Tuple

from governance.adapters.mappings import _split_csv, from_watsonx_facts
from governance.compliance.adapters import PlatformComplianceAdapter
from governance.compliance.metadata_bridge import infer_controls_and_evidence

FactsSource = Callable[[str], Mapping[str, Any]]


def factsheet_facts_source(
    client: Any,
    container_type: Optional[str] = None,
    container_id: Optional[str] = None,
) -> FactsSource:
    """Build a facts source from an AIGovFactsClient (ibm-aigov-facts-client).

    Uses ``client.assets.get_model(...).get_custom_facts()``. ``container_type``
    is ``"space"`` or ``"project"``; leave both arguments as ``None`` to use the
    container the client was created with.
    """

    def fetch(model_id: str) -> Mapping[str, Any]:
        model = client.assets.get_model(
            model_id=model_id, container_type=container_type, container_id=container_id
        )
        return model.get_custom_facts() or {}

    return fetch


class WatsonxComplianceAdapter(PlatformComplianceAdapter):
    """Compliance adapter backed by watsonx.governance AI Factsheets."""

    def __init__(self, facts_source: FactsSource):
        self._facts_source = facts_source
        self._facts: Dict[str, Dict[str, Any]] = {}
        self._resolved: Dict[str, Tuple[Set[str], Set[str]]] = {}

    def facts(self, model_id: str) -> Dict[str, Any]:
        """Return the model's facts, fetched once per adapter instance."""
        if model_id not in self._facts:
            self._facts[model_id] = dict(self._facts_source(model_id) or {})
        return self._facts[model_id]

    def _resolve(self, model_id: str) -> Tuple[Set[str], Set[str]]:
        if model_id not in self._resolved:
            facts = self.facts(model_id)
            metadata = from_watsonx_facts(
                model_id=model_id,
                model_name=str(facts.get("name") or model_id),
                owner=str(facts.get("owner") or facts.get("business_owner") or "unassigned"),
                business_unit=str(facts.get("business_unit") or "unassigned"),
                facts=facts,
            )
            # Facts may also list controls and evidence explicitly.
            metadata.implemented_controls = _split_csv(facts.get("implemented_controls"))
            metadata.available_evidence = _split_csv(facts.get("available_evidence"))
            metadata.annex_iv_artifacts = _split_csv(facts.get("annex_iv_artifacts"))
            self._resolved[model_id] = infer_controls_and_evidence(metadata)
        return self._resolved[model_id]

    def fetch_controls(self, model_id: str) -> Set[str]:
        return set(self._resolve(model_id)[0])

    def fetch_evidence(self, model_id: str) -> Set[str]:
        return set(self._resolve(model_id)[1])

    def to_system_from_facts(self, model_id: str) -> Dict[str, Any]:
        """Build the compliance-engine input from the factsheet alone."""
        facts = self.facts(model_id)
        extra: Dict[str, Any] = {}
        if "practices" in facts:
            extra["practices"] = _split_csv(facts["practices"])
        if "interacts_with_people" in facts:
            extra["interacts_with_people"] = str(facts["interacts_with_people"]).lower() in {"true", "1", "yes"}
        return self.to_system(model_id, str(facts.get("name") or model_id), facts.get("domain"), **extra)
