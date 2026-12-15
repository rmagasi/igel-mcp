"""TLS verification shared by the IMI client, igel-mcp connect and the setup
wizard: the operating system's trust store (on Windows the certificate store,
where a company CA usually is), plus an optional CA file. httpx alone would
use only the certifi bundle and reject a company CA that Windows trusts."""

from __future__ import annotations

import ssl


def context(ca_file: str | None = None) -> ssl.SSLContext:
    ctx = ssl.create_default_context()          # loads the system store, on Windows ROOT and CA
    if ca_file:
        ctx.load_verify_locations(cafile=ca_file)
        # the file may hold an intermediate or the server certificate itself
        # (what the setup wizard saves), partial chains end there
        ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    return ctx


def explain(error: str, url_host: str) -> str | None:
    """A clear sentence for a failed certificate check, None if it is no such error."""
    text = str(error)
    if "Hostname mismatch" in text or "IP address mismatch" in text:
        return (f"the certificate is not issued for '{url_host}': use the name from the certificate "
                "in the address (the setup wizard's Check certificate shows it)")
    if "certificate has expired" in text:
        return "the server certificate has expired"
    if "CERTIFICATE_VERIFY_FAILED" in text:
        return None
    return None
