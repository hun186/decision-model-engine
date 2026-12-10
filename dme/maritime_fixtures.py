"""Seeded fictional maritime illustration fixtures; not photographs."""
from __future__ import annotations
import hashlib
import json
import random
from pathlib import Path

STATE="Assess only visible cues in this fictional maritime image. Each question is independent. Do not infer identity, location, intent, or actual emergency status."
PREDICATES={
 "vessel_visible":("船舶或船體可見","a recognizable vessel or identifiable vessel structure"),
 "naval_style":("軍艦外觀","a vessel with clearly recognizable naval-warship appearance"),
 "fishing_vessel":("漁船","a clearly recognizable fishing vessel with fishing gear"),
 "cargo_vessel":("貨船","a recognizable cargo or container ship, not a detached container"),
 "sailboat":("帆船","a recognizable sailing boat"),
 "rescue_craft":("救援艇外觀","a recognizable rescue-type small boat, not an orange flotation device alone"),
 "person_in_water":("人員在水中","a person visibly in the water, not aboard a vessel"),
 "person_distress_cue":("人員疑似求救","a person in the water visibly signaling or showing a clear distress cue, not merely wearing flotation gear"),
 "floating_debris":("漂流障礙物","detached floating cargo, logs or other large debris, not a navigational buoy or wave crest"),
 "navigation_buoy":("航道浮標","a recognizable marine navigation buoy"),
 "oil_like_sheen":("疑似油膜","a visually distinct oil-like sheen, without inferring chemical identity"),
 "ship_heavy_smoke":("船舶大量冒煙","a conspicuous heavy smoke plume visibly originating from a vessel"),
 "multiple_vessels":("多艘船舶","at least two recognizable vessels"),
 "low_visibility":("低能見度","obvious fog or substantial atmospheric visibility obstruction"),
 "rough_sea":("明顯風浪","substantial whitecaps or breaking waves"),
 "lifesaving_gear":("救生裝備","a visible life jacket, life ring or similar recognizable flotation equipment"),
}
QUESTIONS={key:{"type":"noul","instructions":f"Is there {description} in the image?",
    "criteria":{"true":f"The image visibly contains {description}.","false":f"The image does not visibly contain {description}."}}
    for key,(_,description) in PREDICATES.items()}
LABELS={k:v[0] for k,v in PREDICATES.items()}
SCENARIOS={
 "empty":(), "naval_appearance":("naval",), "fishing":("fishing",),
 "cargo":("cargo",), "sailing":("sail",), "rescue_boat":("rescue",),
 "swimmer":("swimmer",), "distress_signal":("distress",),
 "floating_container":("container",), "floating_log":("log",),
 "navigation_marker":("buoy",), "oil_like_patch":("sheen",),
 "heavy_smoke":("smoke",), "two_vessels":("fishing","cargo"),
 "fog_generic_vessel":("fog",), "rough_water":("rough",),
 "empty_life_ring":("ring",), "fishing_with_ring":("fishing_ring",),
 "cargo_and_debris":("cargo","log"), "rescue_and_distress":("rescue","distress"),
}
VESSELS={"naval":"naval_style","fishing":"fishing_vessel","cargo":"cargo_vessel",
         "sail":"sailboat","rescue":"rescue_craft","smoke":None,"fog":None,
         "fishing_ring":"fishing_vessel"}


def gold_for(objects,rough):
    gold=dict.fromkeys(QUESTIONS,0)
    count=sum(o in VESSELS for o in objects)
    gold["vessel_visible"]=int(count>0)
    gold["multiple_vessels"]=int(count>1)
    gold["rough_sea"]=int(rough)
    for o in objects:
        if o in VESSELS and VESSELS[o]:gold[VESSELS[o]]=1
        if o in ("swimmer","distress"):gold["person_in_water"]=1
        if o=="distress":gold["person_distress_cue"]=1
        if o in ("distress","rescue","ring","fishing_ring"):gold["lifesaving_gear"]=1
        if o in ("container","log"):gold["floating_debris"]=1
        if o=="buoy":gold["navigation_buoy"]=1
        if o=="sheen":gold["oil_like_sheen"]=1
        if o=="smoke":gold["ship_heavy_smoke"]=1
        if o=="fog":
            gold["low_visibility"]=1
            for key in ("naval_style","fishing_vessel","cargo_vessel","sailboat","rescue_craft"):gold[key]=None
    return gold


def render(seed,objects):
    from PIL import Image,ImageDraw,ImageFilter
    rng=random.Random(seed)
    w,h=512,352
    horizon=rng.randint(115,172)
    sky=rng.choice(((133,179,213),(166,190,204),(184,176,168),(119,151,178)))
    sea=rng.choice(((36,90,120),(47,108,124),(53,76,100),(61,112,139)))
    img=Image.new("RGB",(w,h),sky)
    draw=ImageDraw.Draw(img)
    for y in range(horizon):
        draw.line((0,y,w,y),fill=tuple(min(255,int(v+y/horizon*24)) for v in sky))
    for y in range(horizon,h):
        draw.line((0,y,w,y),fill=tuple(max(0,int(v-(y-horizon)*.07)) for v in sea))
    for _ in range(52):
        x=rng.randrange(w);y=rng.randrange(12,horizon-12)
        draw.ellipse((x,y,x+rng.randint(12,65),y+rng.randint(3,10)),
                     fill=tuple(min(255,v+rng.randint(7,28)) for v in sky))
    rough="rough" in objects or ("fog" not in objects and rng.random()<.22)
    for _ in range(520):
        x=rng.randrange(w);y=rng.randrange(horizon+3,h)
        length=rng.randint(4,27 if rough else 15)
        c=tuple(max(0,min(255,v+rng.randint(-23,32))) for v in sea)
        draw.line((x,y,x+length,y+rng.choice((-1,0,1))),fill=c,width=rng.choice((1,1,2)))
    if rough:
        for _ in range(42):
            x=rng.randrange(w);y=rng.randrange(horizon+15,h);n=rng.randint(12,44)
            draw.line([(x,y),(x+n//2,y-3),(x+n,y+2)],fill=(216,233,238),width=2)
    positions=[o for o in objects if o!="rough"]
    if len(positions)>1:
        anchors=[rng.randint(105,175),rng.randint(335,405)]
        if rng.random()<.5:anchors.reverse()
    else:anchors=[rng.randint(190,322)]
    for i,o in enumerate(positions):
        x=anchors[i]; y=rng.randint(horizon+65,min(h-35,horizon+145))
        size=rng.uniform(.65,.95) if len(positions)>1 else rng.uniform(.85,1.35)
        if o=="fog":size=rng.uniform(.7,1);y=horizon+37
        mirror=rng.choice((-1,1))
        def p(px,py):return (round(x+mirror*px*size),round(y+py*size))
        def poly(points,fill):draw.polygon([p(*pt) for pt in points],fill=fill)
        def line(points,fill,width=2):draw.line([p(*pt) for pt in points],fill=fill,width=max(1,round(width*size)))
        def box(x0,y0,x1,y1):
            aa,bb=p(x0,y0),p(x1,y1)
            return (min(aa[0],bb[0]),min(aa[1],bb[1]),max(aa[0],bb[0]),max(aa[1],bb[1]))
        def rect(x0,y0,x1,y1,fill):draw.rectangle(box(x0,y0,x1,y1),fill=fill)
        def oval(x0,y0,x1,y1,fill):draw.ellipse(box(x0,y0,x1,y1),fill=fill)
        pale=(218,221,214); dark=(48,58,65)
        hull=rng.choice(((48,64,78),(42,92,112),(99,108,110),(103,69,55)))
        if o in VESSELS:
            poly([(-86,-12),(83,-12),(62,8),(-70,8)],hull)
            line([(-90,10),(-30,13),(65,10),(92,6)],(167,197,209),2)
            if o=="naval":
                poly([(-41,-12),(-33,-39),(12,-39),(31,-12)],(127,140,146))
                rect(-20,-52,3,-39,(139,151,157));line([(-10,-52),(-10,-76)],dark)
                line([(-25,-61),(7,-61)],dark);oval(-6,-76,5,-69,pale)
                poly([(41,-12),(44,-20),(60,-20),(65,-12)],(125,139,145))
            elif o in ("fishing","fishing_ring"):
                rect(-30,-43,12,-12,pale);rect(-20,-36,5,-26,dark)
                line([(12,-12),(26,-69),(40,-12)],(110,88,51),3)
                for k in range(6):line([(26,-60),(35+k*5,-14)],(149,128,79),1)
                if o=="fishing_ring":oval(-60,-32,-36,-8,(232,103,34));oval(-54,-26,-42,-14,hull)
            elif o=="cargo":
                for k in range(6):
                    for j in range(2+rng.randrange(2)):
                        rect(-66+k*20,-13-(j+1)*13,-48+k*20,-14-j*13,rng.choice(((161,72,48),(60,110,134),(176,150,81),(107,113,107))))
                rect(55,-55,74,-12,pale);rect(56,-49,72,-42,dark)
            elif o=="sail":
                line([(0,-12),(0,-102)],dark,2)
                poly([(2,-98),(2,-17),(61,-17)],pale)
                poly([(-3,-75),(-3,-18),(-45,-18)],(235,231,211))
            elif o=="rescue":
                poly([(-83,-13),(-72,-24),(66,-24),(84,-12),(64,5),(-65,5)],(222,94,34))
                rect(-16,-37,17,-23,dark)
                for k in (-37,31):
                    oval(k-5,-42,k+5,-32,(180,142,107));rect(k-7,-31,k+7,-18,(242,122,35))
            else:
                rect(-28,-37,24,-12,pale);rect(-20,-31,17,-22,dark)
                rect(28,-44,37,-12,dark)
                if o=="smoke":
                    for k in range(13):
                        px=33+k*5;py=-45-k*4;q=10+k
                        oval(px-q,py-q,px+q,py+q,rng.choice(((56,57,61),(77,77,80),(89,91,92))))
        elif o in ("swimmer","distress"):
            oval(-9,-25,9,-7,(rng.randint(154,203),119,90))
            oval(-18,-8,18,8,(39,61,72) if o=="swimmer" else (239,115,31))
            if o=="distress":
                line([(-9,-4),(-22,-29),(-20,-52)],(191,142,104),6)
                oval(-25,-56,-16,-47,(191,142,104))
            else:line([(-14,-3),(-33,0),(-42,2)],(191,142,104),4)
        elif o=="container":
            poly([(-48,-24),(37,-32),(52,0),(-38,6)],(156,77,49))
            for k in range(9):line([(-43+k*10,-22),(-35+k*10,3)],(112,60,44),2)
        elif o=="log":
            poly([(-63,-5),(49,-21),(59,-9),(-57,8)],(125,92,58))
            line([(-50,-2),(44,-16)],(183,141,96),2);line([(-4,-7),(10,-24)],(125,92,58),4)
        elif o=="buoy":
            oval(-25,-9,25,12,(173,56,41));rect(-10,-41,10,0,(187,63,45))
            poly([(-14,-42),(0,-65),(14,-42)],(190,64,49));rect(-5,-73,5,-63,pale)
        elif o=="ring":
            oval(-27,-11,27,17,(233,104,34));oval(-16,-5,16,11,sea)
            for k in (-18,18):line([(k,-8),(k,13)],pale,4)
        elif o=="sheen":
            for k,c in enumerate(((77,110,121),(93,110,151),(112,133,103),(154,119,108),(94,132,147))):
                oval(-90+k*9,-17+k*4,85-k*9,13-k*2,c)
    if "fog" in objects:
        img=Image.blend(img.filter(ImageFilter.GaussianBlur(2.2)),Image.new("RGB",(w,h),(187,196,202)),.57)
    else:img=img.filter(ImageFilter.GaussianBlur(rng.uniform(.15,.65)))
    return img,gold_for(objects,rough)


def generate(root,*,per_scenario=16,seed=20261210):
    if type(per_scenario) is not int or not 1<=per_scenario<=100:raise ValueError("per_scenario must be 1..100")
    root=Path(root);root.mkdir(parents=True,exist_ok=False);(root/"images").mkdir()
    records=[]
    for rep in range(per_scenario):
        for index,(scenario,objects) in enumerate(SCENARIOS.items()):
            num=rep*len(SCENARIOS)+index;scene=f"S{num+1:05d}"
            image,gold=render(seed+num*7919,objects)
            rel=f"images/{scene}.png";image.save(root/rel,optimize=False)
            records.append({"image_id":scene,"scene_id":scene,"variant":"base","scenario":scenario,
                "path":rel,"sha256":hashlib.sha256((root/rel).read_bytes()).hexdigest(),"gold":gold})
    manifest={"schema":"d3-maritime-procedural-v2","source":"deterministic fictional illustrations, template-stratified",
        "seed":seed,"per_scenario":per_scenario,"state":STATE,"questions":QUESTIONS,"labels_zh":LABELS,"images":records,
        "limitations":["scene configurations vary but share drawing templates; not independent real-world samples",
                       "labels derived from renderer, not independent human photographic annotation",
                       "visible cues only; no actual emergency or vessel identity verification"]}
    path=root/"dataset.json";path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return path
