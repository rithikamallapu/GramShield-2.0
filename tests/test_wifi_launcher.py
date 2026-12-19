"""Guard against accidental public or loopback demo links."""

import pytest
import start_wifi


@pytest.mark.parametrize(
    "value", ["127.0.0.1", "0.0.0.0", "172.32.1.2", "8.8.8.8", "example.com"]
)
def test_refuse_non_lan_address(value):
    with pytest.raises(SystemExit, match="private"):
        start_wifi.select_address(value)


def test_lan_launcher_uses_selected_interface(monkeypatch):
    monkeypatch.setattr(start_wifi, "select_address", lambda _: "192.168.1.23")
    monkeypatch.setattr(start_wifi, "interpreter", lambda: "python")
    monkeypatch.setattr(start_wifi.sys, "argv", ["start_wifi.py", "--no-browser"])
    calls = []
    monkeypatch.setattr(
        start_wifi.subprocess, "run", lambda args, **opts: calls.append(args)
    )
    start_wifi.main()
    (cmd,) = calls
    for k in ("--server.address", "--browser.serverAddress"):
        assert cmd[cmd.index(k) + 1] == "192.168.1.23"
