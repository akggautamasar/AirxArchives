"""Conservative reader extraction from the pinned Ghalib Pollen edition.
Tag semantics documented in upstream pollen.rkt at commit 03fcabc61d8b00dc7415aeaddc009957688e4f8c.
Keep original raw blocks unchanged. Unrecognized syntax stays in the review queue.
"""
import re
FOOTNOTE=re.compile(r"◊ح(?:\['(?:شروع|آخر|ساکت)\])?\{[^{}◊\n]+\}")
QITAH=re.compile(r"(?m)^([ \t]*)◊ق\{([^{}◊]+)\}[ \t]*$")
def recover_blocks(record):
    result=[]
    for block in record.get("blocks",[]):
        if block.get("status")!="needs_markup_review":
            result.append(block);continue
        raw=block.get("raw_block","")
        clean=re.sub(" "+FOOTNOTE.pattern+r"(?= )","",raw)
        clean=FOOTNOTE.sub("",clean)
        clean=QITAH.sub(lambda m: "\n"+m.group(2).strip()+"\n",clean)
        if any(c in clean for c in "◊{}") or not clean.strip():
            result.append(block);continue
        groups=[[line.strip() for line in group.splitlines() if line.strip()] for group in re.split(r"\n\s*\n",clean.strip()) if group.strip()]
        if not groups or not all(groups):
            result.append(block);continue
        # These forms have fixed stanza sizes; fail closed on uncertain boundaries.
        size={"ghazal":2,"couplet":2,"rubai":4}.get(block.get("type"))
        if size and any(len(g)!=size for g in groups):
            result.append(block);continue
        result.append(dict(block,stanzas=groups,status="parsed_unreviewed",extraction_method="documented_pollen_footnotes_and_qitah"))
    return result
