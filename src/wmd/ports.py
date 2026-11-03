"""Semantic boundaries, not shape-only claims of interchangeability."""
from dataclasses import dataclass
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class Interface:
    observation: str
    action: str
    forecast_steps: int


COSMOS_ROBOCASA_V1 = Interface(
    "robocasa.three_rgb224.proprio9.raw_bottom_up.v1",
    "robocasa.osc_pose7.denormalized.base_delta20hz.v1", 32,
)


class Simulator(Protocol):
    interface: Interface

    def reset(self, seed: int) -> dict[str, Any]: ...
    def observe(self) -> dict[str, Any]: ...
    def step(self, action: Sequence[float]) -> dict[str, Any]: ...
    def close(self) -> None: ...


class CandidateModel(Protocol):
    interface: Interface

    def generate(self, observation: dict[str, Any], instruction: str, seed: int) -> dict[str, Any]: ...


class Scorer(Protocol):
    def score(self, legal_evidence: Sequence[dict[str, Any]]) -> Sequence[float]: ...


class Selector(Protocol):
    def select(self, candidate_ids: Sequence[str], scores: Sequence[float]) -> str: ...


class OutcomeEvaluator(Protocol):
    """Privileged, executed only on the simulator/analysis side."""
    def evaluate(self, episode_evidence: dict[str, Any]) -> dict[str, Any]: ...


def require_compatible(producer: Interface, consumer: Interface) -> None:
    if producer != consumer:
        raise ValueError(f"Incompatible interfaces: {producer!r} != {consumer!r}; explicit adapter required")
