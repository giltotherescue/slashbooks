# Development notes

Start with the [contributor guide](../CONTRIBUTING.md) to install the checkout
and run the tests.

## Demo books

With the development environment active, create a fictional company in a new
directory outside the checkout:

```sh
books demo init ~/Documents/books/northstar-demo
cd ~/Documents/books/northstar-demo
books queue list --entity .
```

Use a different path if the demo directory already exists.

## Local plugin testing

Install the [plugin from a local checkout](../README.md#install-from-a-copy-on-your-computer),
then open the agent in the demo company directory. From the repository root,
run `scripts/refresh-codex-local-plugin` after changing the Codex plugin or
its skills; start a new Codex thread after the refresh. The script syncs the
installed cache and opens the plugin detail page when needed.

Use the [agent conformance suite](agent-conformance.md) to check skill behavior
against synthetic books. See [release validation](../AGENTS.md#validation-and-release-checks)
before publishing plugin changes.

## Reusable connectors and account catalog starters

To add a reusable connector, put it in `src/bookkeeping/connectors/`, register
its subcommand in `src/bookkeeping/cli.py`, document any company configuration,
and test parsing, normalization, and account mapping. Keep API downloads
separate from posting unless the accounting treatment is deterministic and
tested. Keep one-company integrations in the company folder; see
[custom connectors](connectors.md#custom-connectors-connect-to-anything).

For a new account catalog starter, update the starter account definitions and
register the business type in `src/bookkeeping/entity.py`. Test that `books entity init`
seeds the accounts without an entity-local Beancount chart file.
