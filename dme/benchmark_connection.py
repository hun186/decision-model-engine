"""Operator-only connection and telemetry policy; no public service settings."""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

LOOPBACK_HOSTS=("127.0.0.1","localhost","::1")
LAN_NETWORKS=tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))


def trusted_lan_ipv4(host):
    try:
        address=ipaddress.IPv4Address(host)
    except (ValueError,TypeError):
        return False
    return any(address in net for net in LAN_NETWORKS)


def benchmark_endpoint(value,*,trusted_lan_http=False):
    """Only operator-specified private IPv4 HTTP or ordinary verified HTTPS."""
    if not isinstance(value,str) or not value or any(c.isspace() or ord(c)<32 for c in value) or "\\" in value:
        raise ValueError("invalid benchmark endpoint")
    if "://" not in value:
        # Shorthand deliberately accepts only IPv4, with optional port.
        host,sep,port=value.partition(":")
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            raise ValueError("use IPv4[:port] or an explicit http(s) URL") from None
        value="http://"+host+":"+ (port if sep else "11434")
    try:
        u=urlsplit(value)
        if (u.scheme not in ("http","https") or not u.hostname or
            u.username is not None or u.password is not None or u.query or u.fragment or
            u.port==0 or u.path not in ("","/") or "?" in value or "#" in value):
            raise ValueError("invalid benchmark endpoint")
        if u.scheme=="http" and u.hostname not in LOOPBACK_HOSTS:
            if not trusted_lan_http or not trusted_lan_ipv4(u.hostname):
                raise ValueError("remote HTTP requires --trusted-lan-http and a literal RFC1918 IPv4")
    except ValueError as exc:
        raise ValueError(str(exc)) from None
    return value.rstrip("/")


GPU_QUERY=("--query-gpu=uuid,name,memory.total,memory.used,memory.free,utilization.gpu",
           "--format=csv,noheader,nounits")


def gpu_command(mode,target=None):
    """Fixed read-only command. SSH target is a local operator-owned alias or host."""
    if mode=="local":
        if target is not None:
            raise ValueError("SSH target only valid in ssh mode")
        return ["nvidia-smi",*GPU_QUERY]
    if mode=="ssh":
        if not isinstance(target,str) or len(target)>200 or not re.fullmatch(r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9_][A-Za-z0-9_.-]*",target):
            raise ValueError("use an SSH config alias or user@host (no options, port or shell syntax)")
        return ["ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes",
                "-o","ConnectTimeout=3","-o","ClearAllForwardings=yes","-o","ForwardAgent=no",
                "-o","ForwardX11=no","-o","PermitLocalCommand=no",target,"nvidia-smi",*GPU_QUERY]
    if mode=="none" and target is None:
        return None
    raise ValueError("invalid GPU monitoring configuration")
