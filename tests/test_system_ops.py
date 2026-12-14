"""Tests for system_ops (Requirements 8.1). No real package managers are run."""

from __future__ import annotations

from unittest.mock import MagicMock, mock_open, patch

import pytest

from pipewire_controller import system_ops
from pipewire_controller.system_ops import (
    InstallRecipe,
    detect_distro,
    distro_supported,
    get_recipe,
    render_commands,
    run_recipe,
    tool_installed,
)


def _proc(lines, returncode=0):
    p = MagicMock()
    p.stdout = iter(lines)
    p.returncode = returncode
    return p


def test_tool_installed_true_and_false():
    with patch("shutil.which", return_value="/usr/bin/x") as w:
        assert tool_installed("x") is True
        w.assert_called_once_with("x")
    with patch("shutil.which", return_value=None):
        assert tool_installed("x") is False


def test_detect_distro_parses_os_release():
    content = 'NAME="Ubuntu"\nID=Ubuntu\nVERSION_ID="24.04"\nnoequals\n'
    with patch("builtins.open", mock_open(read_data=content)):
        assert detect_distro() == ("ubuntu", "24.04")


def test_detect_distro_missing_keys_and_missing_file():
    with patch("builtins.open", mock_open(read_data="NAME=x\n")):
        assert detect_distro() == ("unknown", "")
    with patch("builtins.open", side_effect=OSError):
        assert detect_distro() == ("unknown", "")


@pytest.mark.parametrize("distro", ["arch", "debian", "fedora", "ubuntu"])
@pytest.mark.parametrize("component", ["qpwgraph", "easyeffects", "pipewire-jack"])
def test_get_recipe_known(distro, component):
    r = get_recipe(distro, component)
    assert r is not None
    assert (r.distro_id, r.component) == (distro, component)
    assert r.commands


def test_get_recipe_unknown():
    assert get_recipe("gentoo", "qpwgraph") is None
    assert get_recipe("arch", "nothing") is None


def test_distro_supported():
    assert distro_supported("fedora")
    assert not distro_supported("gentoo")


def test_render_commands_replaces_sudo():
    r = InstallRecipe("x", "y", [["SUDO", "apt-get", "install", "-y", "p"], ["echo", "hi"]])
    assert render_commands(r) == ["sudo apt-get install -y p", "echo hi"]


def test_build_argv_and_shell_quote():
    assert system_ops._build_argv(["SUDO", "ls"]) == ["pkexec", "ls"]
    assert system_ops._build_argv(["ls"]) == ["ls"]
    assert system_ops._shell_quote("") == "''"
    assert system_ops._shell_quote("a-b/c") == "a-b/c"
    assert system_ops._shell_quote("a b'c") == "'a b'\\''c'"


def test_run_recipe_success_batches_sudo_and_calls_callbacks():
    recipe = InstallRecipe(
        "x",
        "y",
        [["SUDO", "mkdir", "-p", "/a b"], ["SUDO", "ldconfig"], ["echo", "done"]],
    )
    out_cb = MagicMock()
    with patch("subprocess.Popen", side_effect=[_proc(["l1\n"]), _proc(["l2\n"])]) as popen:
        ok, out = run_recipe(recipe, stdout_cb=out_cb)
    assert ok is True
    assert out == "l1\nl2\n"
    assert popen.call_count == 2
    assert popen.call_args_list[0].args[0] == [
        "pkexec",
        "sh",
        "-c",
        "mkdir -p '/a b' && ldconfig",
    ]
    assert popen.call_args_list[1].args[0] == ["echo", "done"]
    assert [c.args[0] for c in out_cb.call_args_list] == ["l1\n", "l2\n"]


def test_run_recipe_nonzero_exit_stops_and_reports():
    recipe = InstallRecipe("x", "y", [["false"], ["echo", "never"]])
    err_cb = MagicMock()
    with patch("subprocess.Popen", return_value=_proc(["boom\n"], returncode=3)) as popen:
        ok, out = run_recipe(recipe, stderr_cb=err_cb)
    assert ok is False
    assert "boom" in out and "code 3" in out
    assert popen.call_count == 1
    err_cb.assert_called_once()


def test_run_recipe_command_not_found():
    recipe = InstallRecipe("x", "y", [["nonexistent-tool"]])
    err_cb = MagicMock()
    with patch("subprocess.Popen", side_effect=FileNotFoundError("nonexistent-tool")):
        ok, out = run_recipe(recipe, stderr_cb=err_cb)
    assert ok is False
    assert "Command not found" in out
    err_cb.assert_called_once()


def test_run_recipe_empty_recipe_succeeds():
    with patch("subprocess.Popen") as popen:
        assert run_recipe(InstallRecipe("x", "y", [])) == (True, "")
    popen.assert_not_called()
