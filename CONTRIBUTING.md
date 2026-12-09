# Contributing to Slashbooks

If you have something you want to add or improve, a pull request is welcome.

## Set up and test

Clone your fork and open the checkout. Use Python 3.11 or newer. On Debian or
Ubuntu, install `python3-venv` first. Create and activate a virtual environment:

```sh
python3 -m venv .venv && source .venv/bin/activate
```

On Windows PowerShell, use `py -3 -m venv .venv` and then
`.\.venv\Scripts\Activate.ps1`. Once the environment is active:

```sh
python -m pip install -e .
python -m unittest discover -s tests
```

For a focused run while you work, use `python -m unittest tests.test_statement_import`
or replace the module with the one you changed. See the [development notes](docs/development.md)
for demo books and local plugin testing.

## Open a pull request

Create a branch in your fork, make the change, and open a PR against `main`.
Explain what changed, why it helps, and what you tested. Add a regression test
when you fix a bug. A draft PR is fine if you want early feedback.

Use synthetic fixtures and keep demo company folders outside the checkout.
Don't commit real books, financial exports, generated company reports, or credentials.
Report security problems privately using the [security policy](SECURITY.md).
