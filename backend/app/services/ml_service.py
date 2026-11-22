"""Inference from the approved aggregate reference LCA artifact only."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np


class ModelArtifactError(RuntimeError):
    """Missing, malformed or incompatible inference artifact."""


class ReferenceLCA:
    def __init__(self, artifact: dict[str, Any]):
        if artifact.get("artifact_schema_version") != "1.0":
            raise ModelArtifactError("Unsupported LCA inference artifact schema")
        self.artifact = artifact
        self.features = list(artifact.get("features", []))
        self.class_labels = list(artifact.get("classes", []))
        self.priors = np.asarray(artifact.get("class_priors", []), dtype=float)
        self.probabilities = np.asarray(artifact.get("conditional_response_probabilities", []), dtype=float)
        if (not self.features or len(set(self.features)) != len(self.features) or not self.class_labels
                or self.priors.shape != (len(self.class_labels),)
                or self.probabilities.shape != (len(self.class_labels), len(self.features))
                or not np.isfinite(self.priors).all() or (self.priors <= 0).any()
                or not np.isclose(self.priors.sum(), 1.0, atol=1e-6)
                or not np.isfinite(self.probabilities).all()
                or ((self.probabilities < 0) | (self.probabilities > 1)).any()):
            raise ModelArtifactError("LCA artifact has invalid priors, classes, or item probabilities")

    @classmethod
    def load(cls, path: Path) -> "ReferenceLCA":
        try:
            with Path(path).open("r", encoding="utf-8") as handle:
                return cls(json.load(handle))
        except FileNotFoundError as exc:
            raise ModelArtifactError(f"Approved model artifact not found: {Path(path).name}") from exc
        except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
            if isinstance(exc, ModelArtifactError):
                raise
            raise ModelArtifactError("Approved model artifact is unreadable or incompatible") from exc

    def predict_proba(self, responses: dict[str, int]) -> list[float]:
        missing = set(self.features) - set(responses)
        extra = set(responses) - set(self.features)
        if missing or extra:
            raise ValueError(f"Feature mismatch; missing={sorted(missing)}, unexpected={sorted(extra)}")
        values=[]
        for feature in self.features:
            value=responses[feature]
            if isinstance(value, bool) or value not in (0, 1):
                raise ValueError(f"Feature {feature} must be an observed 0/1 response")
            values.append(int(value))
        x=np.asarray(values,dtype=int)
        probs=np.clip(self.probabilities,1e-15,1-1e-15)
        log_joint=np.log(self.priors)+(x[None,:]*np.log(probs)+(1-x[None,:])*np.log1p(-probs)).sum(axis=1)
        log_joint-=np.max(log_joint)
        posterior=np.exp(log_joint); posterior/=posterior.sum()
        return [float(value) for value in posterior]

    def classify(self, responses: dict[str, int]) -> dict[str, Any]:
        posterior=self.predict_proba(responses)
        index=int(np.argmax(posterior))
        return {"model_version":self.artifact["model_version"],"class_code":self.class_labels[index]["code"],
                "provisional_label":self.class_labels[index]["label"],"posterior_probabilities":{
                    item["code"]:posterior[i] for i,item in enumerate(self.class_labels)},
                "maximum_posterior":posterior[index],"provisional_only":True,
                "limitations":self.artifact["limitations"]}
