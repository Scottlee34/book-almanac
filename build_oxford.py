import re,json,html,collections
from pathlib import Path
read=lambda p:Path(p).read_text(encoding='utf-8')
a=json.loads(read('ywcct-meta.json')); a.sort(key=lambda x:(int(x.get('volume') or 99),int(x.get('page','0').split('-')[0]) if x.get('page','0').split('-')[0].isdigit() else 0))
s=json.loads(read('oxford-source.json'))
reviews={}
def clean(t):
 return html.unescape(re.sub('<[^>]*>','',t)).strip()
for i,x in enumerate(a):
 v=int(x.get('volume') or {634:27,632:26}.get(i,0))
 t=re.sub(r'^\d+\s*\*?\s*','',clean(x['title'][0]))
 if not v or re.match('Index|Erratum|Correction to|Preface|Books Received|Introduction$',t,re.I):continue
 y=v+(1990 if v<=7 else 1993 if v<10 else 1992)
 w=', '.join(' '.join((b.get('given',''),b.get('family',''))).strip() for b in x.get('author',[]))
 reviews[i]=[str(y),v,t,w,x.get('page','201–219' if i==634 else ''),'https://doi.org/'+x['DOI']]
for t,w,p,d in s['idx']:reviews[700+int(d[-2:])]=['2026',34,t,w,p,'https://doi.org/10.1093/ywcct/'+d]
names='情动理论 动物研究 数字人文 残障研究 生态批评 女性主义理论 电影理论 植物理论 塑料研究 诗学 大众文化 后殖民理论 后人类主义 精神分析 科学与医学 戏剧与表演 理论反思 视觉文化'.split()
zh=dict(zip([x[0] for x in s['idx']],names))
zh.update({'Feminisms':'女性主义理论','Modern European Philosophy':'现代欧洲哲学'})
more=read('oxford-more.txt')+"""
435|Film Rhythm after Sound: Technology, Music, and Performance|有声时代的电影节奏|Lea Jacobs|以早期有声电影为例，拆解对白、配乐、演员动作与剪辑怎样共同组织时间。|https://www.ucpress.edu/books/film-rhythm-after-sound/hardcover
435|Closed Circuits: Screening Narrative Surveillance|闭合回路|Garrett Stewart|考察监控录像怎样进入电影叙事，让角色的窥视与观众的观看彼此映照。|https://www.degruyterbrill.com/document/doi/10.7208/9780226201351/html
435|The Feel-Bad Film|令人不适的电影|Nikolaj Lübecker|分析导演怎样通过挫折、焦虑与拒绝宣泄，让观众反思自己从影像中期待什么。|https://edinburghuniversitypress.com/book-the-feel-bad-film.html
435|Realism as Protest: Kluge, Schlingensief, Haneke|作为抗议的现实主义|Tara Forrest|通过电影、戏剧和电视中的形式实验，说明现实主义如何挑战主流媒体对现实的界定。|https://www.jstor.org/stable/j.ctv371bpk8
435|Farocki/Godard: Film as Theory|法罗基与戈达尔：电影作为理论|Volker Pantenburg|比较两位导演怎样借镜头的并置与重复，把具体可见的画面变成抽象思考的工具。|https://www.ikkm-weimar.de/publikationen/schriftenreihe/farocki-godard-film-as-theory/
"""
rows=[]
def add(ids,c,t,w,b,url):
 topics=list(dict.fromkeys(zh[reviews[j][2]] for j in ids))
 f=' · '.join(topics)
 tags=['批评与文化理论']
 for k,fields in [
 ('电影理论','电影学'),('视觉文化','艺术 艺术史 媒介学'),('数字人文|信息行动主义|故障女性主义|互联网|数字|监控','媒介学'),('数据女性主义|人工智能','计算机与人工智能'),('精神分析','精神分析'),('情动理论|诗学|文学|小说|细读|批评与真理','文学与诗学'),('动物研究|生态批评|植物理论|塑料研究|人类世|气候','生态人文'),('女性主义|性别|酷儿','性别研究'),('哲学|后人类主义|可塑性|美学|模仿、表现|电影作为理论|理论挽歌','哲学'),('美学|模仿、表现','美学'),('建构种族|考古学','人类学'),('神经多样性|残障|侏儒症','残障研究')]:
  if re.search(k,f+c):tags.extend(fields.split())
 why={'诗性语言的革命':'克里斯蒂娃将精神分析与符号学引入诗学，影响了后来的女性主义文学理论。'}.get(c,'')
 rows.append([reviews[ids[0]][0],12,0,f,c,t,w,b,why,url or '',reviews[ids[0]][5],int(bool(why)),ids,list(dict.fromkeys(tags))])
for j,(n,c,t,w,b,url) in enumerate(s['now']):
 add([700+int(i) for i in n.split(',')],c,t,w,b,'' if j==28 else url)
add([704],'诗艺诸篇','Ars Poeticas','Juliana Spahr','六首诗借古老的诗艺写作传统，串起珊瑚、流行音乐与同伴之爱，追问诗歌如何参与政治生活。此诗集见综述公开引言。','https://www.weslpress.org/9780819502971/ars-poeticas/')
fix=iter([2,3,1,0,5,4])
for n,t,c,w,b,*links in s['old']+[z.split('|') for z in more.splitlines() if z]:
 ids=list(map(int,n.split(',')))
 u=links[0] if links else ''
 if n=='563':
  t=str(next(fix))
  if t=='0':c='静物：芭芭拉·洛登《旺达》笔记';b='细读芭芭拉·洛登执导并主演的《旺达》，从画面的停滞与人物的游荡探究女性生活如何被观看。'
 if t.isdigit():
  r=[r for r in a[ids[0]].get('reference',[]) if r.get('volume-title') and not r.get('article-title')][int(t)]
  t=clean(r['volume-title'])
  if r.get('DOI'):u='https://doi.org/'+r['DOI']
 add(ids,c,t,w,b,u)
print(collections.Counter(x[0] for x in rows),len(rows),len(reviews),len(set(j for x in rows for j in x[12])))
print([r[4:7] for r in rows if r[11]])
print([v for v in reviews.values() if v[2] not in zh and v[0]>'2018'][:2])
h=read('awards-base.txt')
old=json.loads(h.split('const data=')[1].split(', awards=')[0])
assert len(old)==445 and all(all(x[4:8]) for x in rows)
print(set(r[5] for r in rows)&set(r[5] for r in old))
h=h.replace("return x[0].includes('–')","return x[1]===12?'综述论文提及 · 牛津年评':x[0].includes('–')")
# 书评与研讨会书目：在 extra-books.json 中逐条录入，字段说明见 README.md
extra=[]
# 出版年：pub-years.json 按原文书名记录，新书也可直接写在 extra-books.json 的 pub_year；查不到时填 null
pub=json.loads(read('pub-years.json'))
domains=re.findall("'([^']+)'",h.split('const domains=[')[1].split(']')[0])+['批评与文化理论','文学与诗学','性别研究','生态人文','精神分析','残障研究']
for n,x in enumerate(json.loads(read('extra-books.json')),1):
 miss=[k for k in ('topic','zh','title','author','summary','sources','fields') if not x.get(k)]
 bad=[f for f in x.get('fields',[]) if f not in domains]
 src=x.get('sources') or []
 wrong=[s for s in src if s.get('kind') not in ('书评','综述','研讨会') or not all(s.get(k) for k in ('source','year','url'))]
 assert not miss and not bad and not wrong,f'extra-books.json 第 {n} 条有误：缺少 {miss}，未知领域 {bad}，来源有误 {wrong}'
 assert 'pub_year' in x or x['title'] in pub,f'extra-books.json 第 {n} 条缺少 pub_year（查不到请填 null）'
 assert pub.get(x['title']) in (None,x.get('pub_year',pub.get(x['title']))),f"{x['title']} 的出版年与 pub-years.json 不一致"
 if x.get('pub_year'):pub[x['title']]=x['pub_year']
 src=sorted(src,key=lambda s:-int(s['year']))
 extra.append([str(src[0]['year']),14 if src[0]['kind']=='研讨会' else 13,0,x['topic'],x['zh'],x['title'],x['author'],x['summary'],x.get('note',''),x.get('book_url',''),src[0]['url'],int(bool(x.get('classic'))),[],x['fields'],[[2 if s['kind']=='研讨会' else 1,s['kind']+'提及 · '+s['source'],str(s['year']),s['url']] for s in src]])
assert len({x[5] for x in extra})==len(extra),'extra-books.json 有重复书名，请合并来源'
h=h.replace("list.map(d=>'<span>'+d[0]+'　'+sourceName(d)+'</span>')","list.flatMap(d=>d[14]?d[14].map(s=>'<span>'+s[2]+'　'+esc(s[1])+'</span>'):['<span>'+d[0]+'　'+sourceName(d)+'</span>'])")
# 同一年内，被多家评介的新书排在前面
assert 'a[1]-b[1]' in h
h=h.replace("a[1]-b[1]","Math.min(a[1],13)-Math.min(b[1],13)||(b[14]||[]).length-(a[14]||[]).length")
def js(x):return json.dumps(x,ensure_ascii=False).replace('<',r'\u003c')
h=h.replace('const id=s=>',"""const reviews="""+js({j:reviews[j] for x in rows for j in x[12]})+""";
awards.push(['牛津年评',"The Year’s Work in Critical and Cultural Theory","按综述卷年编排。书目来自公开摘要、可见片段及配套书目核对，不代表评奖或排名。","https://academic.oup.com/ywcct/about"],
 ['其他书评与综述','Book Reviews','按书评或综述的发表年份编排，出处见书卡左上角。',''],['研讨会','Symposia','按研讨会举办年份编排，出处见书卡左上角。','']);
data.push(..."""+js(rows+extra)+""");
const kinds=['奖项','书评与综述','研讨会'],hasKind=(x,k)=>x[14]?x[14].some(s=>s[0]===k):k===(x[1]<12?0:1);
const id=s=>""")
h=h.replace('人文与科学 · 获奖书目年鉴','人文与科学 · 书目年鉴').replace('获奖年份','收录年份').replace('按官方奖项年份','奖项按官方年份').replace('仅收正式','奖项仅收正式').replace("awards.length+' 个奖项","awards.filter((_,i)=>i<12).length+' 个奖项").replace('条获奖记录','条记录').replace('选择年份浏览该届作品','按授奖年份或年评卷年浏览').replace("const domains=['数学'", "const domains=['数学'").replace("'电影学','媒介学'];","'电影学','媒介学','批评与文化理论','文学与诗学','性别研究','生态人文','精神分析','残障研究'];").replace('function topics(x){','function topics(x){if(x[1]>=12)return x[13];').replace('function card(row){','function card(row){if(row[1]>=12)return oxCard(row);')
h=h.replace('<div class="panel">','<div class="panel"><div class="intro"><b>按来源筛选</b></div><div class="pick" id="kinds"></div>')
h=h.replace("awards.map(([n,e,s,u],i)=>'<p>'+link(u,n)","awards.map(([n,e,s,u],i)=>!data.some(x=>x[1]===i)?'':'<p>'+(u?link(u,n):n)")
h=h.replace('</style>',"""[hidden]{display:none!important}.oxcard .award span{background:#e2ebf4}.oxcard .award,.oxcard a{color:#244e79}.oxcard .links{display:block;line-height:1.6}.oxcard .links small{margin:3px 0 10px;display:block}.oxcard{border-top:3px solid #56799a;overflow-wrap:anywhere}.bar{flex-wrap:wrap}.oxcard.gold{border-top-color:#b18043}@media(max-width:650px){.bar{position:static}}#kinds{padding-bottom:13px;margin-bottom:13px;border-bottom:1px solid #ece9df}</style>""")
h=h.replace('let explicitYear=false;',"""const esc=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function citation(j){
 const [y,v,t,w,p,u]=reviews[j];
 return link(esc(u),esc(t))+'<small>'+esc(w)+' · '+y+' 年第 '+v+' 卷'+(p?' · 第 '+esc(p)+' 页':'')+'</small>'
}
function oxCard(x){
 const [y,i,r,t,c,b,a,s,p,u,v,z,refs]=x;
 return '<article class="oxcard '+(z?'gold':'')+'">'+badges(x)+'<div class="tag">'+(z?'<strong>经典</strong>　':'')+esc(t)+'</div><h3>'+esc(c)+'</h3><i>'+esc(b)+'</i><small>'+esc(a)+'</small><p>'+esc(s)+'</p><aside>'+esc(p)+'</aside><div class="links">'+refs.map(citation).join('')+(x[14]||[]).map(s=>link(esc(s[3]),esc(s[1].replace('提及','')))+'<br>').join('')+(u?link(esc(u),'书籍资料'):'')+'</div></article>'
}
let explicitYear=false,kind=-1;
const kindBar=id('kinds'),kindList=[-1,...kinds.keys()].map(k=>[k,unique(data.filter(x=>k<0||hasKind(x,k)).map(x=>x[5])).length]).filter(([k,n])=>n);
kindBar.innerHTML=kindList.map(([k,n])=>'<button type="button" data-k="'+k+'">'+(k<0?'全部来源':kinds[k])+' · '+n+' 本</button>').join('');
kindBar.onclick=e=>{const b=e.target.closest('button');if(!b)return;kind=+b.dataset.k;if(mode===0&&!explicitYear)mode=1;render()};""")
h=h.replace(" let chosen=",""" if(kind>=0)filtered=filtered.filter(x=>hasKind(x,kind));
 kindBar.querySelectorAll('button').forEach(b=>{const on=+b.dataset.k===kind;b.classList.toggle('active',on);b.setAttribute('aria-pressed',on)});
 let chosen=""")
h=h.replace('...x.slice(3,9),','...x.slice(3,9),...(x[14]||[]).map(s=>s[1]),...(x[12]||[]).flatMap(j=>reviews[j]),')
h=h.replace("search.value='';updateFilters()","search.value='';kind=-1;updateFilters()")
# 书卡作者行下标出版年，与左上角的获奖或评介年份分开
titles=list(dict.fromkeys(r[5] for r in old+rows+extra))
unknown=[t for t in titles if not pub.get(t)]
print('出版年待查',len(unknown),unknown)
for a_,b_ in [("+'</i><small>'+a+'</small>'+","+'</i><small>'+a+'</small>'+pubLine(b)+"),("'</i><small>'+esc(a)+'</small><p>'","'</i><small>'+esc(a)+'</small>'+pubLine(b)+'<p>'")]:
 assert h.count(a_)==1,a_
 h=h.replace(a_,b_)
h=h.replace('const id=s=>','const pubYears='+js({t:pub[t] for t in titles if pub.get(t)})+",pubLine=t=>'<small class=\"pub\">'+(pubYears[t]?(typeof pubYears[t]==='number'?'出版于 '+pubYears[t]+' 年':pubYears[t]):'出版年待查')+'</small>';\nconst id=s=>",1)
h=h.replace('</style>','.pub{margin-top:4px;color:#6b6257}</style>',1)
for fname in ['oxford','annual','humanities','archive','awards-2024-2026']:Path(fname+'.html').write_text(h,encoding='utf8')

