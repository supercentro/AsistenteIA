# Spec Delta

## ADDED Requirements

### Requirement: Latency and token usage are measured
The harness SHALL report retrieval latency in every mode, and in answers mode the generation latency and the input, output and reasoning tokens that the provider returns, per case and as p50, p95 and maximum. A figure the provider does not return SHALL be reported as unknown, never estimated. Measuring SHALL NOT change the request or the answer, and SHALL NOT fail the run.

#### Scenario: Provider returns usage
- **WHEN** an answers run receives usage metadata
- **THEN** the report holds the figures per case and their aggregates, with the number of cases in each

#### Scenario: Provider returns no usage
- **WHEN** a response has no usage metadata, or the fake model is used
- **THEN** the token figures are reported as unknown

#### Scenario: Model call fails
- **WHEN** a model call fails
- **THEN** it contributes no generation latency or tokens to the aggregates and stays listed as a failure

#### Scenario: Latency is not reproducible evidence
- **WHEN** two runs of the same input are compared
- **THEN** latency is shown apart and is not part of the metrics that must be identical
