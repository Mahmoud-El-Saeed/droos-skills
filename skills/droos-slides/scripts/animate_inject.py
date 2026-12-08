#!/usr/bin/env python3
"""Inject native PowerPoint animations into a PptxGenJS-generated .pptx.

Fallback injector for the droos-slides native route when pptx-ts is
unavailable: build with official PptxGenJS 4.0.1, then run this. One
click group of fades in document order; footer zone (y>=6.85in),
full-bleed pictures and hairlines excluded; defaults 650ms/220ms.

Official PptxGenJS (4.0.1) writes neither slide transitions nor entrance
animations. PowerPoint plays both from OOXML inside each slide part:
  * <p:transition>  - how the slide arrives (fade/push/wipe/...)
  * <p:timing>      - the animation timeline (<p:tnLst> ... <p:bldLst>)

This script post-processes the finished deck (zip of XML parts), appending:
  1. a fade transition to every slide, and
  2. one click-group of Fade entrances (presetID=10) over the slide's shapes
     in document order, staggered by --stagger ms (first shape clickEffect,
     the rest withEffect at absolute delays), plus a <p:bldLst> so PowerPoint
     hides animated shapes until their turn.

Shapes excluded: full-bleed background pictures and hairline rules
(height < 0.15"). Everything else stays 100% native/editable.

Usage:
  python3 animate_inject.py in.pptx out.pptx [--transition fade] [--stagger 180] [--duration 500]
"""
import argparse
import io
import re
import zipfile

from lxml import etree

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"p": P, "a": A}
EMU_PER_IN = 914400


def q(tag: str) -> str:
    pre, local = tag.split(":")
    return f"{{{NS[pre]}}}{local}"


def slide_shapes(root) -> list[dict]:
    """All top-level shapes in document order: spid + size in inches."""
    out = []
    for el in root.iter():
        if etree.QName(el).localname not in ("sp", "pic", "graphicFrame", "cxnSp"):
            continue
        cnv = None
        for d in el.iter():
            if etree.QName(d).localname == "cNvPr":
                cnv = d
                break
        if cnv is None:
            continue
        xfrm = el.find(".//a:xfrm", NS)
        cx = cy = y = 0
        if xfrm is not None:
            ext = xfrm.find("a:ext", NS)
            off = xfrm.find("a:off", NS)
            if ext is not None:
                cx = int(ext.get("cx", 0)) / EMU_PER_IN
                cy = int(ext.get("cy", 0)) / EMU_PER_IN
            if off is not None:
                y = int(off.get("y", 0)) / EMU_PER_IN
        out.append({"spid": int(cnv.get("id")), "kind": etree.QName(el).localname,
                    "w": cx, "h": cy, "y": y})
    return out


def is_target(sh: dict) -> bool:
    if sh["w"] >= 12.5 and sh["h"] >= 7.0:   # full-bleed background picture
        return False
    if sh["h"] and sh["h"] < 0.15:            # hairline rules / divider lines
        return False
    if sh.get("y", 0) >= 6.85:                # footer brand / page number zone: always visible
        return False
    return True


def effect_par(eid: int, spid: int, delay: int, node_type: str, dur: int) -> str:
    return (
        f'<p:par><p:cTn id="{eid}" presetID="10" presetClass="entr" presetSubtype="0" '
        f'fill="hold" grpId="0" nodeType="{node_type}">'
        f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
        f'<p:set><p:cBhvr><p:cTn id="{eid + 1}" dur="1" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
        f'<p:to><p:strVal val="visible"/></p:to></p:set>'
        f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
        f'<p:cTn id="{eid + 2}" dur="{dur}"/>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        f'</p:childTnLst></p:cTn></p:par>'
    )


def build_timing(targets: list[dict], stagger: int, dur: int) -> str:
    effects = []
    eid = 5
    for i, sh in enumerate(targets):
        node = "clickEffect" if i == 0 else "withEffect"
        effects.append(effect_par(eid, sh["spid"], i * stagger, node, dur))
        eid += 3
    blds = "".join(f'<p:bldP spid="{s["spid"]}" grpId="0" animBg="1"/>' for s in targets)
    return (
        f'<p:timing xmlns:p="{P}"><p:tnLst>'
        '<p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        '<p:par><p:cTn id="3" fill="hold"><p:stCondLst>'
        '<p:cond delay="indefinite" evt="onClick"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>'
        f'</p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst>{"".join(effects)}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
        '</p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq></p:childTnLst></p:cTn></p:par>'
        f'</p:tnLst><p:bldLst>{blds}</p:bldLst></p:timing>'
    )


def animate_slide(xml_bytes: bytes, transition: str, stagger: int, dur: int) -> tuple[bytes, int]:
    root = etree.fromstring(xml_bytes)
    targets = [s for s in slide_shapes(root) if is_target(s)]

    trans = etree.fromstring(f'<p:transition xmlns:p="{P}" spd="med"><p:{transition}/></p:transition>')
    timing = etree.fromstring(build_timing(targets, stagger, dur))

    ext = root.find(q("p:extLst"))
    if ext is not None:
        ext.addprevious(trans)
        trans.addnext(timing)
    else:
        root.append(trans)
        root.append(timing)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True), len(targets)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inp")
    ap.add_argument("outp")
    ap.add_argument("--transition", default="fade", choices=["fade", "push", "wipe", "cut", "cover", "split", "dissolve"])
    ap.add_argument("--stagger", type=int, default=220)
    ap.add_argument("--duration", type=int, default=650)
    args = ap.parse_args()

    zin = zipfile.ZipFile(args.inp)
    zout = zipfile.ZipFile(args.outp, "w", zipfile.ZIP_DEFLATED)
    slide_re = re.compile(r"^ppt/slides/slide\d+\.xml$")
    for item in zin.infolist():
        data = zin.read(item.filename)
        if slide_re.match(item.filename):
            data, n = animate_slide(data, args.transition, args.stagger, args.duration)
            print(f"{item.filename}: {n} shapes animated")
        zout.writestr(item, data)
    zin.close()
    zout.close()
    print("wrote", args.outp)


if __name__ == "__main__":
    main()
