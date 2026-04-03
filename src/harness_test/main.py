"""harness-test CLI entry point."""

import typer

from harness_test.cli import init, report, run

app = typer.Typer(
    name="harness-test",
    help="Test your Claude Code harness components.",
    no_args_is_help=True,
)

app.command()(init)
app.command()(run)
app.command()(report)

if __name__ == "__main__":
    app()
