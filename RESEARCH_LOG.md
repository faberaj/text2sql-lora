# Research log

Real dates. Each entry: what was asked, what was tried, what came out, and what decision changed.

## 2026-12-11 · Setup and pre-registration

- **Asked:** can a small model fine-tuned with LoRA write SQL that runs correctly on databases it never saw?
- **Tried:** downloaded Spider 1.0 from the official distribution and checked its SHA-256 against an independent re-host (they match). Built a training environment on an RTX 4060 (8 GB): Unsloth, PEFT, TRL, TensorBoard.
- **Came out:** 7,000 train, 1,034 dev and 2,147 test questions; 166 + 206 SQLite databases.
- **Decision:** wrote PREREGISTRATION.md before running any model, with the test set held out for a single final evaluation.
