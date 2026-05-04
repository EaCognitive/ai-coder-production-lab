# ADR 0001: Deterministic Workflow First

## Status

Accepted

## Context

The lab needs to demonstrate production AI-system boundaries while remaining runnable in CI without model credentials.

## Decision

Use deterministic services for safety, retrieval, classification, confidence, and response composition. Keep prompt assets and typed contracts in place so LLM-backed agents can replace deterministic internals later.

## Consequences

Tests are stable and fast. The code demonstrates governance and evaluation discipline without relying on a specific model provider.
