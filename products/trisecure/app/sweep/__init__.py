"""Paid scan gate — one $29.99 payment unlocks one scan; report kept forever."""

from .runner import SweepGateError, run_paid_sweep

__all__ = ["SweepGateError", "run_paid_sweep"]
