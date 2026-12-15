"""ODBC Driver 18 on demand: pin, download check, installer arguments."""

import hashlib
import sys

import pytest

from igel_mcp import odbcdriver as od


def test_pin_is_complete_and_from_microsoft():
    p = od.pin()
    assert p.url.startswith("https://download.microsoft.com/") and p.url.endswith("msodbcsql.msi")
    assert len(p.sha256) == 64 and p.version.startswith("18.")


def test_download_refuses_a_different_file(tmp_path, monkeypatch):
    import httpx

    body = b"not the driver"

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield body

    monkeypatch.setattr(httpx, "stream", lambda *a, **k: Resp())
    dest = tmp_path / "msodbcsql18.msi"
    with pytest.raises(RuntimeError, match="Microsoft changed the file"):
        od.download(dest, od.Pin("18.x", "https://download.microsoft.com/x.msi", "0" * 64))
    assert not dest.exists()
    good = od.Pin("18.x", "https://download.microsoft.com/x.msi", hashlib.sha256(body).hexdigest().upper())
    assert od.download(dest, good).read_bytes() == body


def test_installer_accepts_the_license_and_closes_nothing(tmp_path):
    args = od.msiexec_args(tmp_path / "a.msi", tmp_path / "a.log")
    assert "/qn" in args and "IACCEPTMSODBCSQLLICENSETERMS=YES" in args
    assert "MSIRESTARTMANAGERCONTROL=DisableShutdown" in args and "/norestart" in args


@pytest.mark.skipif(sys.platform == "win32", reason="the real install runs in the Windows CI test")
def test_install_off_windows_points_to_microsoft():
    ok, msg = od.install()
    assert not ok and od.LICENSE_PAGE in msg

