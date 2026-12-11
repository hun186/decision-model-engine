"""Operator-owned, local-only native benchmark settings (separate from service profiles)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from .benchmark_connection import benchmark_endpoint, gpu_command, LOOPBACK_HOSTS
from .native_model_contract import QUESTION_CAPS, validate_d3_tag, validate_d3_endpoint

DEFAULT_CONFIG=Path("config/private/benchmark.json")
MAX_CONFIG_BYTES=131072


class StrictModel(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,hide_input_in_errors=True)


class BenchmarkModel(StrictModel):
    provider: Literal["kev","clef","d3"]
    model: str=Field(min_length=1,max_length=200)
    enabled: bool=True

    @model_validator(mode="after")
    def check(self):
        if not self.model.strip() or self.model!=self.model.strip() or any(ord(c)<32 for c in self.model):
            raise ValueError("invalid model identity")
        if self.provider=="d3":validate_d3_tag(self.model)
        return self


class BenchmarkConfig(StrictModel):
    version: Literal[1]=1
    endpoint: str
    trusted_lan_http: bool=False
    models: list[BenchmarkModel]=Field(default_factory=list,max_length=20)
    discover: bool=False
    gpu_monitor: Literal["none","local","ssh"]="none"
    gpu_ssh_target: str|None=None
    gpu_interval: float=Field(default=2.0,ge=1,le=60)
    datasets: list[StrictInt]=Field(default_factory=lambda:[40],min_length=1,max_length=3)
    batches: list[StrictInt]=Field(default_factory=lambda:[1,5,10,20,40,64,80,100],min_length=1,max_length=100)
    quality_batches: list[StrictInt]=Field(default_factory=lambda:[20,40,64,80,100],min_length=1,max_length=100)
    repeat: StrictInt=Field(default=3,ge=1,le=5)
    quality_repeat: StrictInt=Field(default=1,ge=1,le=5)
    compare_shared: bool=False
    case_workers: Literal[1,2]=1

    @model_validator(mode="after")
    def check(self):
        self.endpoint=benchmark_endpoint(self.endpoint,trusted_lan_http=self.trusted_lan_http)
        if self.gpu_monitor=="local" and urlsplit(self.endpoint).hostname not in LOOPBACK_HOSTS:
            raise ValueError("local monitor requires loopback inference endpoint")
        gpu_command(self.gpu_monitor,self.gpu_ssh_target)
        if any(m.enabled and m.provider=="d3" for m in self.models):
            validate_d3_endpoint(self.endpoint)
            if self.trusted_lan_http or self.case_workers!=1 or self.gpu_monitor=="ssh":
                raise ValueError("D3 text benchmark requires local single-worker settings")
        if len({(m.provider,m.model) for m in self.models})!=len(self.models):
            raise ValueError("duplicate model entry")
        if not self.discover and not any(m.enabled for m in self.models):
            raise ValueError("enable a model or discovery")
        if self.batches[0]!=1:
            raise ValueError("first probe batch must be 1")
        for values in (self.batches,self.quality_batches):
            if len(values)!=len(set(values)) or any(not 1<=v<=100 for v in values):
                raise ValueError("invalid batch list")
        if len(self.datasets)!=len(set(self.datasets)) or any(v not in (40,100,200) for v in self.datasets):
            raise ValueError("invalid dataset list")
        return self


def _unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate configuration key")
        result[k]=v
    return result


def load_config(path):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_CONFIG_BYTES+1)
    if len(raw)>MAX_CONFIG_BYTES:
        raise ValueError("benchmark configuration size limit exceeded")
    return BenchmarkConfig.model_validate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=_unique))


def parse_model(value):
    provider,sep,model=value.partition("=")
    if not sep or provider not in QUESTION_CAPS or not model.strip():
        raise argparse.ArgumentTypeError("use kev=installed-tag, clef=installed-tag or d3=installed-tag")
    if provider=="d3":
        try:validate_d3_tag(model)
        except ValueError as exc:raise argparse.ArgumentTypeError(str(exc)) from exc
    return provider,model


def apply_config(args,config):
    """Explicit CLI values override config; trust must not follow a different endpoint."""
    if config is None:
        return args
    if args.url is None:
        args.url=config.endpoint
        if args.trusted_lan_http is None:
            args.trusted_lan_http=config.trusted_lan_http
    else:
        # Do not inherit cleartext permission for a CLI-selected destination.
        if args.trusted_lan_http is None:
            args.trusted_lan_http=False
    # Explicit CLI model list/discovery replaces configured model selection.
    if args.model is None and args.discover is None:
        args.model=[(m.provider,m.model) for m in config.models if m.enabled]
        args.discover=config.discover
    if args.gpu_monitor is None:
        # A configured telemetry host is associated with its configured endpoint.
        args.gpu_monitor=config.gpu_monitor if args.url==config.endpoint else "none"
        if args.gpu_ssh_target is None and args.gpu_monitor=="ssh":
            args.gpu_ssh_target=config.gpu_ssh_target
    elif args.gpu_monitor=="ssh" and args.gpu_ssh_target is None and args.url==config.endpoint:
        args.gpu_ssh_target=config.gpu_ssh_target
    for name in ("gpu_interval","batches","quality_batches","repeat","quality_repeat","compare_shared"):
        if getattr(args,name) is None:
            setattr(args,name,getattr(config,name))
    if args.case_workers is None:
        args.case_workers=config.case_workers if args.quality_only else 1
    if args.datasets is None and args.input is None:
        args.datasets=",".join(map(str,config.datasets))
    return args


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--endpoint",required=True)
    p.add_argument("--trusted-lan-http",action="store_true")
    p.add_argument("--model",type=parse_model,action="append",default=[])
    p.add_argument("--discover",action="store_true")
    p.add_argument("--case-workers",type=int,choices=(1,2),default=1)
    p.add_argument("--out",type=Path,default=DEFAULT_CONFIG)
    a=p.parse_args()
    try:
        cfg=BenchmarkConfig(endpoint=a.endpoint,trusted_lan_http=a.trusted_lan_http,
            models=[BenchmarkModel(provider=v,model=m) for v,m in a.model],discover=a.discover,case_workers=a.case_workers)
    except ValueError:
        p.error("invalid benchmark configuration; specify a valid endpoint and models or --discover")
    a.out.parent.mkdir(parents=True,exist_ok=True)
    try:
        with a.out.open("x",encoding="utf-8") as f:
            f.write(json.dumps(cfg.model_dump(),ensure_ascii=False,indent=2)+"\n")
    except FileExistsError:
        p.error("configuration already exists; edit it directly, no overwrite")
    print("Saved local benchmark configuration:",a.out)


if __name__=="__main__":
    main()
