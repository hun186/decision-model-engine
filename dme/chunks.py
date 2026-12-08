"""Deterministic complete-coverage character windows, not token budgeting."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Chunk:
    start: int
    end: int
    text: str

def split_text(text:str, size:int, overlap:int) -> list[Chunk]:
    if not text or size<1 or not 0<=overlap<size: raise ValueError('invalid window')
    chunks=[]; start=0
    while start<len(text):
        end=min(len(text),start+size)
        if end<len(text):
            # Prefer a nearby paragraph/sentence boundary, never omit text.
            floor=start+max(overlap+1,size*3//4)
            cut=max(text.rfind(sep,floor,end) for sep in ('\n','。','！','？'))
            if cut>=floor: end=cut+1
        chunks.append(Chunk(start,end,text[start:end]))
        if end==len(text): break
        start=end-overlap
    return chunks
