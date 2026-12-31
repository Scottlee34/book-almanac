"""Build-only winner-card precedence. Source records/provenance are never deleted."""
from collections import defaultdict
import unicodedata, re

def norm(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().translate(
        str.maketrans({'’': "'", '‘': "'", '‐': '-', '‑': '-'})).split())

def key(t, a):
    ident=(norm(t), norm(a))
    return ALIASES.get(ident,ident)

# Only individually verified aliases are admitted; neither a bare title nor a fuzzy
# similarity score is an identity key. Separate volumes/collections are distinct.
PAIRS=[
 (("Hegel’s Century: Alienation and Recognition in the Age of Revolution","Jon Stewart"),("Hegel’s Century: Alienation and Recognition in a Time of Revolution","Jon Stewart")),
 (("Averroes on Intellect: From Aristotelian Origins to Aquinas’ Critique","Stephen R. Ogden"),("Averroes on Intellect: From Aristotelian Origins to Aquinas's Critique","Stephen Ogden")),
 (("Aesthetics in Grief and Mourning: Philosophical Reflections on Coping with Loss","Kathleen Marie Higgins"),("Aesthetics in Grief and Mourning: Philosophical Reflections on Coping with Loss","Kathleen Higgins")),
 (("The Entanglement: How Art and Philosophy Make Us Who We Are","Alva Noë"),("The Entanglement: How Art and Philosophy Make Us What We Are","Alva Noë")),
]
ALIASES={tuple(map(norm,x)):tuple(map(norm,y)) for x,y in PAIRS}

def compact(winners, others, awards, tiers, reviews):
    groups=defaultdict(list); linked=defaultdict(list)
    for r in winners:groups[key(r[5],r[6])].append(r)
    for r in others:
        k=key(r[5],r[6])
        if k in groups:linked[k].append(r)
    gone=set(); audit=[]
    for k, review_rows in linked.items():
        aw=groups[k]; ranked=sorted(aw,key=lambda r:(r[0],-r[1]),reverse=True)
        primary=ranked[0]
        meta={'awards':[], 'links':[], 'aliases':[]}
        seen=set()
        def add(y,label,url,tier='',kind='reference'):
            if not url:return
            token=(str(y),label,url)
            if token in seen:return
            seen.add(token);meta['links'].append([str(y),label,url,tier,kind])
        for r in ranked:
            y,idx=r[:2]; label=('APA 前身 · Matchette 奖' if '–' in y else awards[idx][0])
            meta['awards'].append([y,idx]);add(y,label,r[10],tiers[idx],'award')
            if r[9]!=r[10]:add('', '获奖书资料',r[9],kind='book')
        for r in review_rows:
            for alias in (r[4],r[5],r[6]):
                if alias and alias not in primary[4:7] and alias not in meta['aliases']:meta['aliases'].append(alias)
            if len(r)>14 and r[14]:
                for kind,label,y,url,t in r[14]:add(y,label,url,t,'review')
            else:
                refids=r[12] if len(r)>12 else []
                for ref in refids:
                    cy,vol,title,author,pages,url=reviews[str(ref)]
                    note=r[15].get(str(ref),'') if len(r)>15 and r[15] else ''
                    add(cy,'牛津年评 · '+title+(' · '+note if note else ''),url,tiers[len(awards)],'review')
                if not refids:add(r[0],'牛津年评',r[10],tiers[len(awards)],'review')
            if r[9]:add('','相关版本／书籍资料',r[9],kind='book')
        primary.extend([None]*(17-len(primary)));primary[16]=meta
        gone.update(map(id,ranked[1:]));gone.update(map(id,review_rows))
        audit.append((primary,aw,review_rows))
    return [r for r in winners if id(r) not in gone],[r for r in others if id(r) not in gone],audit
