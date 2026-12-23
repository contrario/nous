## NOUS Behavioral Diff | Incomplete

6 compared, 1 added, 0 removed, 2 failed

Findings in compared files: 2 critical, 2 warning, 9 info

- <code>cross_world_command.nous</code> baseline syntax invalid, candidate static checks passed, no semantic comparison
- <code>dream_lucid_test.nous</code> estimated USD per cycle 0.000375 to 0.000375
  - souls modified <code>Dreamer</code>
  - info <code>cost</code> <code>Soul Dreamer: model changed claude-sonnet → claude-sonnet-4-6</code>
- <code>dream_test.nous</code> estimated USD per cycle 0.000375 to 0.000375
  - souls modified <code>Oracle</code>
  - info <code>cost</code> <code>Soul Oracle: model changed claude-sonnet → claude-sonnet-4-6</code>
- <code>gate_alpha.nous</code> estimated USD per cycle 0.016875 to 0.016875
- <code>immune_test.nous</code> estimated USD per cycle 0.005005 to 0.009375
  - souls modified <code>Processor, Collector, Reporter</code>
  - info <code>cost</code> <code>Soul Processor: model changed deepseek-v3 → deepseek-flash</code>
  - info <code>cost</code> <code>Soul Collector: model changed claude-sonnet → claude-sonnet-4-6</code>
  - warning <code>cost</code> <code>Soul Reporter: tier changed Cerebras → Tier1</code>
  - info <code>cost</code> <code>Soul Reporter: model changed llama-8b → deepseek-flash</code>
  - critical <code>cost</code> <code>Total cost change: +87.3%</code> <code>$0.005005 → $0.009375 per cycle</code>
- <code>kerberus.nous</code> estimated USD per cycle 0.000750 to 0.000750
  - souls modified <code>Recon</code>
  - info <code>cost</code> <code>Soul Recon: model changed claude-sonnet-4-5 → claude-sonnet-4-6</code>
- <code>mitosis_test.nous</code> estimated USD per cycle 0.005005 to 0.009375
  - souls modified <code>Analyzer, Reporter, Scanner</code>
  - info <code>cost</code> <code>Soul Analyzer: model changed deepseek-v3 → deepseek-flash</code>
  - warning <code>cost</code> <code>Soul Reporter: tier changed Cerebras → Tier1</code>
  - info <code>cost</code> <code>Soul Reporter: model changed llama-8b → deepseek-flash</code>
  - info <code>cost</code> <code>Soul Scanner: model changed claude-sonnet → claude-sonnet-4-6</code>
  - critical <code>cost</code> <code>Total cost change: +87.3%</code> <code>$0.005005 → $0.009375 per cycle</code>
- <code>noesis_alpha.nous</code> baseline syntax invalid, candidate static checks passed, no semantic comparison
- <code>tests/listener_delivery/pair.nous</code> added, no paired comparison

