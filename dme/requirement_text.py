"""Loss-aware structured text import; not an unrestricted semantic parser."""
import re
from .core import Requirement, Aspect

HEADER=re.compile(r"^【(要項|背景|範圍|面向|分工)(?: ([A-Za-z0-9_.-]{1,100}))?】(?:[ \t]*(.*))?$")
MAX_TEXT=100000

def parse_requirement_text(source:str):
    """Parse explicit section markers. Reject ambiguous or unassigned text."""
    if not isinstance(source,str) or not source.strip() or len(source)>MAX_TEXT:
        raise ValueError('requirement text must contain 1..100000 characters')
    sections=[]
    offset=0
    for line in source.splitlines(keepends=True):
        raw=line.rstrip('\r\n')
        h=HEADER.fullmatch(raw)
        if h:
            name,ident,inline=h.groups()
            if (name in ('要項','面向')) != bool(ident):
                raise ValueError('section ID missing or unexpected')
            sections.append({'name':name,'id':ident,'parts':[inline or ''],'start':offset,'end':offset+len(line)})
        elif raw.lstrip().startswith('【'):
            raise ValueError('unknown or malformed section header')
        elif sections:
            sections[-1]['parts'].append(raw)
            sections[-1]['end']=offset+len(line)
        elif raw.strip():
            raise ValueError('unassigned text before first requirement')
        offset+=len(line)
    requirements=[]; spans=[]; current=None; aspect=None; seen=set(); used=set()
    def finish():
        if current is None: return
        if not current['aspects']: raise ValueError('requirement has no explicit aspects')
        requirements.append(Requirement.model_validate(current))
    for section in sections:
        kind,ident=section['name'],section['id']
        value='\n'.join(section['parts']).strip()
        if not value: raise ValueError('empty section: '+kind)
        if kind=='要項':
            finish()
            if ident in used: raise ValueError('duplicate requirement ID')
            used.add(ident)
            current={'id':ident,'title':value,'aspects':[]}
            aspect=None; seen=set()
        elif current is None:
            raise ValueError('section precedes requirement')
        elif kind in ('背景','範圍'):
            if aspect is not None or kind in seen: raise ValueError('duplicate or misplaced '+kind)
            seen.add(kind);current['background' if kind=='背景' else 'scope']=value
        elif kind=='面向':
            if any(x['id']==ident for x in current['aspects']): raise ValueError('duplicate aspect ID')
            aspect={'id':ident,'focus':value,'units':[]}
            current['aspects'].append(aspect)
        elif kind=='分工':
            if aspect is None or aspect['units']: raise ValueError('duplicate or misplaced unit assignment')
            units=[u.strip() for u in re.split(r'[,，、\n]',value)]
            if any(not u or len(u)>100 for u in units) or len(set(units))!=len(units):
                raise ValueError('invalid or duplicate units')
            aspect['units']=units
        spans.append({'requirement_id':current['id'],'aspect_id':aspect['id'] if aspect else None,
                      'section':kind,'char_start':section['start'],'char_end':section['end']})
    finish()
    if not 1<=len(requirements)<=100: raise ValueError('requirement count must be 1..100')
    return {'requirements':[r.model_dump() for r in requirements],'source_spans':spans,
            'mode':'explicit_sections','requires_review':True}
