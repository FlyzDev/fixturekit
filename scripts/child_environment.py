"""Common repository-only environment policy for synthetic tool subprocesses."""
import os


def child_environment(source=None):
    """Copy host settings except ambient Python/package-manager overrides.

    PATH, Git, proxy/TLS, compiler and other host settings remain trusted.
    This is not a credential filter or a process sandbox.
    """
    if source is None:
        source = os.environ
    env = {name: value for name, value in source.items()
           if not name.upper().startswith(("PYTHON", "UV_", "PIP_"))
           and name.upper() not in ("VIRTUAL_ENV", "__PYVENV_LAUNCHER__")}
    env["PYTHONNOUSERSITE"] = "1"
    env["UV_NO_CONFIG"] = "1"
    return env
