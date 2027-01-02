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


def compact_latest(winners, others, awards, tiers, reviews, ox_idx, extra, attachments):
    """Display one verified identity, preferring the latest primary source year.
    Raw bibliographic records and all source links remain intact.
    """
    groups = defaultdict(list)
    for row in winners + others:
        groups[key(row[5], row[6])].append(row)
    source_roles = {}
    for b in [*extra, *attachments]:
        for s in b.get('sources', ()):
            source_roles[(key(b['title'], b['author']), s['url'])] = s.get('relation', '')
    excluded_notes = ("参考书目", "参考文献", "正文提及", "点名", "列名",
                      "未证实", "未作展开", "未展开", "仅评书中单章", "单章", "摘要提及")
    def yearnum(y):
        m = re.findall(r'\d{4}', str(y))
        return max(map(int, m)) if m else -1
    def source_key(url):
        u=str(url or '').lower().strip().rstrip('/')
        d=re.search(r'(?:doi\.org/|dx\.doi\.org/)(10\.[^?#]+)',u)
        if d:return d.group(1)
        j=re.search(r'jstage\.jst\.go\.jp/article/([^/]+)/(\d+)/(\d+)/[^/]+',u)
        if j:
            journal,vol,issue=j.groups()
            page=re.search(r'/'+vol+r'_(\d+)',u)
            if page:return '10.4216/'+journal+'.'+vol+'.'+issue+'_'+page.group(1)
        return u
    def entries(row):
        idx = row[1]
        if idx < ox_idx:
            label = ('APA 前身 · Matchette 奖' if '–' in row[0] else awards[idx][0])
            yield [str(row[0]), label, row[10], tiers[idx], 'award'], True, 0
        elif idx == ox_idx:
            notes = (row[15] if len(row)>15 else None) or {}
            for ref in row[12] or []:
                y, vol, title, author, pages, url = reviews[str(ref)]
                note = notes.get(str(ref), '')
                primary = note == '明确评述' if note else not any(w in str(row[8] or '') for w in excluded_notes)
                label = '牛津年评 · ' + title + (' · '+note if note else '')
                yield [str(y), label, url, tiers[ox_idx], 'review' if primary else 'reference'], primary, 1
        if len(row)>14 and row[14]:
            for kind, label, y, url, tier in row[14]:
                primary = source_roles.get((key(row[5], row[6]), url), '') in ('', 'primary')
                yield [str(y), label, url, tier, ('symposium' if kind==2 else 'review') if primary else 'reference'], primary, kind
    removed=set(); replacements={}; audit=[]
    for ident, rows in groups.items():
        if len(rows)<2: continue
        material = {id(r):list(entries(r)) for r in rows}
        def score(r):
            ys=[yearnum(e[0]) for e, primary, _ in material[id(r)] if primary]
            return (max(ys, default=-1), int(r[1]<ox_idx), bool(r[7]), -rows.index(r))
        winner=max(rows, key=score)
        out=list(winner); out.extend([None]*max(0,17-len(out)))
        canonical=CANONICAL.get(ident)
        if canonical:
            out[5],out[6]=canonical[:2]
            if canonical[2]:out[9]=canonical[2]
        all_links=[]; seen=set(); alternates=[]; award_list=[]; kinds=set(); aliases=[]
        for row in sorted(rows, key=score, reverse=True):
            for value in (row[4],row[5],row[6]):
                if value and value not in out[4:7] and value not in aliases: aliases.append(value)
            if row[1]<ox_idx: award_list.append([str(row[0]),row[1]]); kinds.add(0)
            for e,primary,kind in material[id(row)]:
                kinds.add(kind)
                token=(source_key(e[2]),e[4])
                if e[2] and token not in seen: seen.add(token);all_links.append(e)
                elif e[2] and token in seen and not any(v[2]==e[2] for v in all_links) and e[2] not in alternates:
                    alternates.append(e[2])
            if row[9] and (str(row[9]), 'book') not in seen:
                seen.add((str(row[9]),'book'));all_links.append(['','相关版本／书籍资料',row[9],'','book'])
        if canonical and canonical[2] and (str(canonical[2]), 'book') not in seen:
            all_links.append(['','官方书籍资料',canonical[2],'','book'])
        all_links.sort(key=lambda e:(e[4]=='book',-yearnum(e[0])))
        valid=[(yearnum(e[0]),e[0]) for row in rows for e,p,_ in material[id(row)] if p]
        out[0]=max(valid)[1] if valid else '年份待核'
        out[16]={'awards':award_list,'links':all_links,'aliases':aliases,'kinds':sorted(kinds),'alternates':alternates}
        if not out[9]:out[9]=next((r[9] for r in rows if r[9]),'')
        replacements[id(winner)]=out
        removed.update(id(r) for r in rows if r is not winner)
        audit.append({'title':out[5],'author':out[6],'year':out[0],'rows':len(rows),'sources':len(all_links)})
    def keep(rows):
        return [replacements.get(id(r),r) for r in rows if id(r) not in removed]
    return keep(winners),keep(others),audit

# Individually audited identities; generated from the companion dedup audit.
ALIASES.update({("hegel's century: alienation and recognition in the age of revolution", 'jon stewart'): ("hegel's century: alienation and recognition in a time of revolution", 'jon stewart'), ("averroes on intellect: from aristotelian origins to aquinas' critique", 'stephen r. ogden'): ("averroes on intellect: from aristotelian origins to aquinas's critique", 'stephen ogden'), ('aesthetics in grief and mourning: philosophical reflections on coping with loss', 'kathleen marie higgins'): ('aesthetics in grief and mourning: philosophical reflections on coping with loss', 'kathleen higgins'), ('the entanglement: how art and philosophy make us who we are', 'alva noë'): ('the entanglement: how art and philosophy make us what we are', 'alva noë'), ('al-ghazālī & the ideal of godlikeness', 'sophia vasalou'): ('al-ghazālī and the ideal of godlikeness', 'sophia vasalou'), ('fundamental things: theory and applications of grounding', 'louis derosset'): ('fundamental things: theory and application of grounding', 'louis derosset'), ("le temps de la langue – sur l'oeuvre de franz rosenzweig", 'emeline durand'): ("le temps de la langue. sur l'œuvre de franz rosenzweig", 'émeline durand'), ("l'universel après l'universalisme", 'markus messling'): ("l'universel après l'universalisme. des littératures francophones du contemporain", 'markus messling'), ("au-delà d'eutyphron : perspectives médiévales et contemporaines sur les fondements de l'éthique", 'ide lévi'): ("au-delà d'euthyphron. perspectives médiévales et contemporaines sur les fondements de l'éthique", 'ide lévi 编'), ('3stepシリーズ6 応用哲学', '松田毅・藤木篤・新川拓哉'): ('3stepシリーズ 応用哲学', '松田毅、藤木篤、新川拓哉 编'), ('統計学再入門', '森元良太'): ('統計学再入門:科学哲学から探る統計思考の原点', '森元良太'), ('the complex tapestry of free will: a free will odyssey', 'robert kane'): ('the complex tapestry of free will: a philosophical odyssey', 'robert kane'), ('the heart & its attitudes', 'stephen darwall'): ('the heart and its attitudes', 'stephen darwall'), ('the ai mirror', 'shannon vallor'): ('the ai mirror: how to reclaim our humanity in an age of machine thinking', 'shannon vallor'), ('felicitous underspecification: contextually sensitive expressions in action', 'jeffrey c. king'): ('felicitous underspecification: contextually sensitive expressions lacking unique semantic values in context', 'jeffrey c. king'), ('what is it like to be an addict?', 'owen flanagan'): ('what is it like to be an addict? understanding substance abuse', 'owen flanagan'), ("barriers to entailment: hume's law and other limits to logical consequence", 'gillian k. russell'): ("barriers to entailment: hume's law and other limits on logical consequence", 'gillian k. russell'), ('korean women philosophers and the ideal of a female sage: essential writings of im yungjidang and gang jeongildang', 'philip j. ivanhoe and hwa yeong wang'): ('korean women philosophers and the ideal of a female sage: essential writings of im yunjidang and gang jeongildang', 'philip j. ivanhoe、hwa yeong wang 编译'), ('j. g. fichte: foundations of the entire wissenschaftslehre and related writings (1794–95)', 'j. g. fichte;daniel breazeale 编译'): ('foundation of the entire wissenschaftslehre and related writings (1794-95)', 'johann gottlieb fichte 著,daniel breazeale 编译'), ('fair opportunity & responsibility', 'david brink'): ('fair opportunity and responsibility', 'david o. brink'), ('responsibility and fair opportunity', 'david o. brink'): ('fair opportunity and responsibility', 'david o. brink'), ('reshaping confucianism: philosophical explorations', 'chenyang li'): ('reshaping confucianism: a progressive inquiry', 'chenyang li'), ('hypothèse matérialiste et pensée radicale: la philosophie de la nature de blaise de parma', 'joël biard'): ('hypothèse matérialiste et pensée radicale : la philosophie de la nature de blaise de parme', 'joël biard'), ("nature & nature's god: a philosophical and scientific defense of aquinas's unmoved mover argument", 'daniel shields'): ("nature and nature's god: a philosophical and scientific defense of aquinas's unmoved mover argument", 'daniel shields'), ('a terribly serious adventure: philosophy at oxford 1900–60', 'nikhil krishnan'): ('a terribly serious adventure: philosophy at oxford, 1900–1960', 'nikhil krishnan'), ('the human evolutionary transition: from animal intelligence to culture', 'enquist, m., ghirlanda, s. and lind, j.'): ('ghirlanda & lind, the human evolutionary transition', 'magnus enquist, stefano ghirlanda & johan lind'), ('the three ethologies: a positive vision for rebuilding human–animal relationships', 'matthew calarco'): ('the three ethologies: a positive vision for rebuilding human-animal relationships', 'matthew calarco'), ('on the figure in general and the body in particular: figurative invention in cinema', 'nicole brenez,ted fendt 译'): ('on the figure in general and the body in particular: figurative invention in cinema', 'nicole brenez'), ('postwar revisited: a global art history', 'okwui enwezor and atreyee gupta (eds.)'): ('postwar revisited: a global art history', 'okwui enwezor、atreyee gupta 编')})
CANONICAL = {('the entanglement: how art and philosophy make us what we are', 'alva noë'): ('The Entanglement: How Art and Philosophy Make Us What We Are', 'Alva Noë', 'https://doi.org/10.1515/9780691239293'), ('al-ghazālī and the ideal of godlikeness', 'sophia vasalou'): ('Al-Ghazālī and the Ideal of Godlikeness', 'Sophia Vasalou', 'https://academic.oup.com/book/59621'), ('fundamental things: theory and application of grounding', 'louis derosset'): ('Fundamental Things: Theory and Applications of Grounding', 'Louis deRosset', 'https://academic.oup.com/book/45749'), ("le temps de la langue. sur l'œuvre de franz rosenzweig", 'émeline durand'): ("Le Temps de la langue. Sur l'œuvre de Franz Rosenzweig", 'Émeline Durand', 'https://books.google.com/books?id=D-MP0AEACAAJ'), ("l'universel après l'universalisme. des littératures francophones du contemporain", 'markus messling'): ("L'Universel après l'universalisme. Des littératures francophones du contemporain", 'Markus Messling', 'https://books.google.com/books?id=reXezwEACAAJ'), ("au-delà d'euthyphron. perspectives médiévales et contemporaines sur les fondements de l'éthique", 'ide lévi 编'): ("Au-delà d'Euthyphron. Perspectives médiévales et contemporaines sur les fondements de l'éthique", 'Ide Lévi 编', 'https://books.google.com/books?id=5ZwKEQAAQBAJ'), ('3stepシリーズ 応用哲学', '松田毅、藤木篤、新川拓哉 编'): ('3STEPシリーズ 応用哲学', '松田毅、藤木篤、新川拓哉 编', 'https://www.showado-kyoto.jp/book/b631329.html'), ('統計学再入門:科学哲学から探る統計思考の原点', '森元良太'): ('統計学再入門：科学哲学から探る統計思考の原点', '森元良太', 'https://ci.nii.ac.jp/ncid/BD08558771'), ("averroes on intellect: from aristotelian origins to aquinas's critique", 'stephen ogden'): ('Averroes on Intellect: From Aristotelian Origins to Aquinas’ Critique', 'Stephen R. Ogden', 'https://doi.org/10.1093/oso/9780192896117.001.0001'), ('the complex tapestry of free will: a philosophical odyssey', 'robert kane'): ('The Complex Tapestry of Free Will: A Philosophical Odyssey', 'Robert Kane', 'https://academic.oup.com/book/58033'), ('the heart and its attitudes', 'stephen darwall'): ('The Heart and Its Attitudes', 'Stephen Darwall', 'https://academic.oup.com/book/56222'), ('the ai mirror: how to reclaim our humanity in an age of machine thinking', 'shannon vallor'): ('The AI Mirror: How to Reclaim Our Humanity in an Age of Machine Thinking', 'Shannon Vallor', 'https://doi.org/10.1093/oso/9780197759066.001.0001'), ('felicitous underspecification: contextually sensitive expressions lacking unique semantic values in context', 'jeffrey c. king'): ('Felicitous Underspecification: Contextually Sensitive Expressions Lacking Unique Semantic Values in Context', 'Jeffrey C. King', 'https://academic.oup.com/book/38972'), ('what is it like to be an addict? understanding substance abuse', 'owen flanagan'): ('What Is It Like to Be an Addict? Understanding Substance Abuse', 'Owen Flanagan', 'https://academic.oup.com/book/59281'), ("barriers to entailment: hume's law and other limits on logical consequence", 'gillian k. russell'): ("Barriers to Entailment: Hume's Law and Other Limits on Logical Consequence", 'Gillian K. Russell', 'https://academic.oup.com/book/51694'), ('korean women philosophers and the ideal of a female sage: essential writings of im yunjidang and gang jeongildang', 'philip j. ivanhoe、hwa yeong wang 编译'): ('Korean Women Philosophers and the Ideal of a Female Sage: Essential Writings of Im Yungjidang and Gang Jeongildang', 'Philip J. Ivanhoe and Hwa Yeong Wang', 'https://academic.oup.com/book/46617'), ('foundation of the entire wissenschaftslehre and related writings (1794-95)', 'johann gottlieb fichte 著,daniel breazeale 编译'): ('J. G. Fichte: Foundations of the Entire Wissenschaftslehre and Related Writings (1794–95)', 'J. G. Fichte；Daniel Breazeale 编译', 'https://ge.nii.ac.jp/ncid/BC15548205'), ('fair opportunity and responsibility', 'david o. brink'): ('Fair Opportunity and Responsibility', 'David O. Brink', 'https://academic.oup.com/book/39317'), ('reshaping confucianism: a progressive inquiry', 'chenyang li'): ('Reshaping Confucianism: A Progressive Inquiry', 'Chenyang Li', 'https://academic.oup.com/book/49411'), ('hypothèse matérialiste et pensée radicale : la philosophie de la nature de blaise de parme', 'joël biard'): ('Hypothèse matérialiste et pensée radicale : la philosophie de la nature de Blaise de Parme', 'Joël Biard', 'https://catalogue.bnf.fr/ark:/12148/cb470973940'), ("nature and nature's god: a philosophical and scientific defense of aquinas's unmoved mover argument", 'daniel shields'): ("Nature and Nature's God: A Philosophical and Scientific Defense of Aquinas's Unmoved Mover Argument", 'Daniel Shields', None), ('a terribly serious adventure: philosophy at oxford, 1900–1960', 'nikhil krishnan'): ('A Terribly Serious Adventure: Philosophy at Oxford, 1900–1960', 'Nikhil Krishnan', 'https://profilebooks.com/work/a-terribly-serious-adventure/'), ('ghirlanda & lind, the human evolutionary transition', 'magnus enquist, stefano ghirlanda & johan lind'): ('The Human Evolutionary Transition: From Animal Intelligence to Culture', 'Enquist, M., Ghirlanda, S. and Lind, J.', 'https://press.princeton.edu/books/hardcover/9780691240756/the-human-evolutionary-transition')}
