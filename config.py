"""Experiment configuration. Every value here is written into each run log."""

MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5"]   # fixed model IDs, no date suffix
EFFORT = "medium"                   # output_config.effort; medium is the default, set explicitly for documentation
MAX_TOKENS = 32000                  # thinking tokens count toward max_tokens
# temperature / top_p / top_k are NOT sent: Claude Haiku 5.5 rejects non-default sampling values.
# Adaptive thinking is on by default and is left at its default.

RUNS = 5
SCENARIOS = ["s1_contact", "s2_insurance", "s3_wizard"]
APPROACHES = ["A", "B1", "B2", "C"]

# "Today" inside the browser during testing (all age / date tests depend on it)
FIXED_TODAY = "2026-12-01"

# USD per million tokens, standard API (input, output). Prompts in this experiment are < 5K tokens.
# Haiku 5.5: platform.claude.com/docs/en/about-claude/pricing (checked 2026-11-25)
# Sonnet 5.5: $2 / $10 (checked 2026-12-03)
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}
