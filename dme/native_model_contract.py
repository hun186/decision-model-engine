"""Conservative D3 text benchmark admission, separate from service profiles."""
import re
from urllib.parse import urlsplit

QUESTION_CAPS={"kev":100,"clef":64,"d3":16}
D3_TAG=re.compile(r"d3(?::(?:latest|(?:2b|4b|9b|27b)(?:-q8_0)?))?\Z")


def validate_d3_tag(model):
    if not isinstance(model,str) or not D3_TAG.fullmatch(model):
        raise ValueError("D3 benchmark requires an explicit supported local D3 tag")
    return model


def validate_d3_endpoint(url):
    u=urlsplit(url)
    if (u.scheme!="http" or u.hostname not in ("127.0.0.1","::1")
            or not u.port or u.username is not None or u.password is not None
            or u.path not in ("","/") or u.query or u.fragment
            or any(c.isspace() for c in url) or "\\" in url):
        raise ValueError("D3 text benchmark requires literal loopback HTTP")
    return url
