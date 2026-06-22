# Contributing to TRATTE

Contributions are welcome: bug reports, fixes, additional transport modes or
emission factors, and documentation improvements.

## Reporting a problem

Open an issue on GitHub with a minimal example and the expected versus actual
result.

## Development setup

TRATTE is a single Python module with no third-party runtime dependencies
(Python 3.8+).

```bash
git clone https://github.com/federicotoson-uni/tratte
cd tratte
python tests/test_tratte.py      # run the tests (all should pass)
python -m tratte --help          # try the command-line interface
```

## Pull requests

1. Fork the repository and create a topic branch.
2. Keep the engine dependency-free, and add a test in `tests/test_tratte.py` for
   any new behaviour.
3. Make sure `python tests/test_tratte.py` passes (CI runs it on every push).
4. Open a pull request describing the change and its rationale.

Emission intensities and chargeable-weight factors should cite their source
(GLEC v3.2 / ISO 14083 where applicable).

## Code of conduct

By participating in this project you agree to abide by the
[Code of Conduct](CODE_OF_CONDUCT.md).
