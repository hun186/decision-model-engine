"""Conservative D3 text benchmark admission, separate from service profiles."""
import re
from urllib.parse import urlsplit
from .benchmark_connection import benchmark_endpoint, trusted_lan_ipv4

QUESTION_CAPS={"kev":100,"clef":64,"d3":16}
D3_TAG=re.compile(r"d3(?::(?:latest|(?:2b|4b|9b|27b)(?:-q8_0)?))?\Z")


def validate_d3_tag(model):
    if not isinstance(model,str) or not D3_TAG.fullmatch(model):
        raise ValueError("D3 benchmark requires an explicit supported local D3 tag")
    return model


def validate_d3_endpoint(url,*,trusted_lan_http=False):
    """Literal loopback or explicitly trusted RFC1918 HTTP only."""
    url=benchmark_endpoint(url,trusted_lan_http=trusted_lan_http)
    u=urlsplit(url)
    local=u.hostname in ("127.0.0.1","::1")
    if (u.scheme!="http" or not u.port or
            not (local or (trusted_lan_http and trusted_lan_ipv4(u.hostname)))):
        raise ValueError("D3 requires literal loopback HTTP or --trusted-lan-http with private IPv4")
    return url


def d3_transport(url):
    return "loopback_http" if urlsplit(url).hostname in ("127.0.0.1","::1") else "trusted_lan_http"
