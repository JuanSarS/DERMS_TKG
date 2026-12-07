# Case C native reliability replay

Policy: case_c_kappa_monotone_v1 (UNCALIBRATED_SENSITIVITY). Model fingerprint: 75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69.
C0 reproduces archived native baseline within absolute tolerance 1e-10: True.
The deployed reliability endpoint executed on the existing OpenDSS engine. Six clean sessions were created and deleted. Each manual context remained at step zero; no annual QSTS job or step was run.

| Scenario | Candidate | SAIDI (h/customer/year) | SAIFI (interruptions/customer/year) | Relative SAIDI vs idle | Relative SAIFI vs idle | Physical status |
|---|---|---:|---:|---:|---:|---|
| C0_FIXED_RATE | fixed | 0.480909147727 | 0.158303049242 | -3.16542409e-06 | -3.20541591e-06 | REFERENCE_BASELINE |
| C1_STRESS_NO_DER | idle | 0.480910670013 | 0.158303556671 | 0 | 0 | INFEASIBLE_DIAGNOSTIC_COMPARATOR |
| C2_STRESS_TKG_DER | area_a | 0.480910642123 | 0.158303547374 | -5.7994561e-08 | -5.87272616e-08 | INFEASIBLE_DIAGNOSTIC_COMPARATOR |
| C2_STRESS_TKG_DER | area_b | 0.48091065315 | 0.15830355105 | -3.50664788e-08 | -3.5509507e-08 | INFEASIBLE_DIAGNOSTIC_COMPARATOR |
| C2_STRESS_TKG_DER | central | 0.480910636934 | 0.158303545645 | -6.87842471e-08 | -6.96532644e-08 | INFEASIBLE_DIAGNOSTIC_COMPARATOR |
| C2_STRESS_TKG_DER | combined | 0.480910630448 | 0.158303543483 | -8.22713542e-08 | -8.33107669e-08 | INFEASIBLE_DIAGNOSTIC_COMPARATOR |

Per-line adjusted rates (failures/ft/year), repairs, permanent fractions, transformers, protection devices, customers and topology are preserved in the native response and JSON. Transformer thermal ageing is NOT_EVALUATED.
The policy remains UNCALIBRATED_SENSITIVITY. C2 results are diagnostic comparators only; all evaluated actions remain physically infeasible and do not demonstrate an operational benefit.

Input file paths and SHA-256 digests are recorded in the JSON. The prior evidence folder and its artifact hashes were not modified.
