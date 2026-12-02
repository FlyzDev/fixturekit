"""Single entry point for the experimental source-checkout Studio tools."""
import importlib
import sys

COMMANDS = {
    "demo": ("collect_reports", ["--demo"], "Recreate the recorded synthetic demo"),
    "check": ("run_all", ["--check"], "Check local execution prerequisites"),
    "run": ("run_all", [], "Execute a fixed synthetic catalog"),
    "verify": ("verify_collection", [], "Verify a completed collection"),
    "render": ("render_report", [], "Render individual validated reports"),
    "summary": ("export_summary", [], "Export a verified Markdown summary"),
    "compare": ("compare_collections", [], "Compare two verified collections"),
    "history": ("history", [], "Save, inspect and browse named snapshots"),
    "desktop": ("desktop", [], "Open the experimental local desktop interface"),
    "github-summary": ("github_summary", [], "Append a verified CI job summary"),
}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args == ["--help"] or args == ["-h"]:
        print("FixtureKit Studio (experimental source-checkout tools)")
        print("Usage: python -m examples.studio COMMAND [OPTIONS]\n")
        print("Start with: python -m examples.studio demo --output-dir studio-demo-local")
        print("Live execution: use check --scope consumers, then run --scope consumers --output-dir studio-run.")
        print("\nCommands:")
        for command, (_, _, description) in COMMANDS.items():
            print(f"  {command:16} {description}")
        print("\nUse COMMAND --help for options. Existing output locations are preserved by the underlying tools.")
        print("Demo and offline tools do not execute device tests; live synthetic execution may download dependencies.")
        return 0
    command = args.pop(0)
    if command not in COMMANDS:
        print("Unknown Studio command. Use --help.", file=sys.stderr)
        return 2
    # Check is always preflight. Run is never silently switched to preflight.
    if command == "run" and any(arg.startswith("--") and "--check".startswith(arg) and arg != "--" for arg in args):
        print("Use the Studio check command for preflight.", file=sys.stderr)
        return 2
    module, prefix, _ = COMMANDS[command]
    tool = importlib.import_module("." + module, __package__)
    return tool.main(prefix + args)


if __name__ == "__main__":
    sys.exit(main())
