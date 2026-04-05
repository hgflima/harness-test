"""harness-test CLI entry point."""

import typer

from harness_test.cli import generate, init, report, run, schema

app = typer.Typer(
    name="harness-test",
    help="Test your Claude Code harness components.",
    no_args_is_help=True,
)

app.command()(init)
app.command()(run)
app.command()(report)
app.command()(schema)
app.command()(generate)

if __name__ == "__main__":
    app()
