import re,json,base64,subprocess,glob,os
U='/mnt/user-data/uploads/';W='/home/claude/w/';os.makedirs(W+'pdf',exist_ok=True)
g=lambda p:glob.glob(U+p)[0]
def pages(p):
    subprocess.run(['pdftotext','-raw',g(p),W+'x.txt'],check=True)
    return open(W+'x.txt',encoding='utf8').read().split('\f')
dp=pages('Dictées-CM1-CM2-Fichier*');mp=pages('Dictées-CM1-CM2-Mots*')
FIX={'nombreusesinventions':'nombreuses inventions','s’affaissaitsous':'s’affaissait sous','centtrente':'cent-trente','citées':'cités','découvririons':'découvririons'}
def join(s):
    o=''
    for l in s.split('\n'):
        l=l.strip()
        if not l:continue
        if not o:o=l
        elif o.endswith('-') and not o.endswith(' -'):o+=l
        else:o+=' '+l
    o=re.sub(r'(\d)\s*er\b',r'\1er',o);o=re.sub(r'(\d)\s*ème',r'\1ème',o)
    for a,b in FIX.items():o=o.replace(a,b)
    return re.sub(r'\s+',' ',o).strip()
def clean(s):
    for p in (r'^http://www\.mysticlolly\S*\s*$',r'^\d Dictées de la semaine \d\s*$',r'^Dictées de la période \d\s*$'):s=re.sub(p,'',s,flags=re.M)
    return s
TOK=re.compile(r"[cs]’est|[A-Za-zÀ-ÿŒœ]+(?:-[A-Za-zÀ-ÿŒœ]+)*")
toks=lambda s:[m.group().lower() for m in TOK.finditer(s)]
DROP={'un','une','le','la','les','des','l','d','s','se'}
IRR={k:v.split() for k,v in {'faire':'fais fait faisons faisait faisaient fit feront font faites faire','aller':'va vais vas allons allez vont allait allaient irais ira iras irons iraient irait','venir':'viens vient viennent venons venait viendrais viendrait viendra','devoir':'dois doit doivent devons devait devaient devra devrons devront','croire':'crois croit croient croyons','falloir':'faut fallait fallu','vouloir':'veux veut veulent voulait','recevoir':'reçoit reçoivent reçois recevons reçu','mettre':'met mets mettent mis','prendre':'prit prend prennent pris','tenir':'tient tiens tenait'}.items()}
STEM={'crier':'crie','emmener':'emm','connaître':'connai','connaitre':'connai','devenir':'dev','appartenir':'appart'}
def comp(e):
    res=[]
    for alt in e.split('/'):
        alt=alt.strip().rstrip('.')
        m=re.match(r'^(.*?)\((\w+)\)\s*$',alt)
        base,suf=(m.group(1).strip(),m.group(2)) if m else (alt,'')
        t=toks(base)
        if len(t)==2 and t[0] in DROP:t=t[1:]
        if not t:continue
        if len(t)>1:res.append(('p',t));continue
        w=t[0];fs={w}
        if suf:fs.add(w+suf)
        for v in list(fs):
            fs|={v+'s',v+'x'}
            if v.endswith('al'):fs.add(v[:-2]+'aux')
        fs|=set(IRR.get(w,[]))
        st=STEM.get(w)
        if not st:
            if w.endswith(('er','ir','re')) and len(w)-2>=4:st=w[:-2]
            elif w.endswith('oir') and len(w)-3>=4:st=w[:-3]
        res.append(('w',fs,st))
    return res
def match(T,ms):
    h=set();n=len(T)
    for m in ms:
        if m[0]=='p':
            k=len(m[1])
            for i in range(n-k+1):
                if T[i:i+k]==m[1]:h.update(range(i,i+k))
        else:
            for i,w in enumerate(T):
                if w in m[1] or (m[2] and w.startswith(m[2]) and len(w)<=len(m[2])+7):h.add(i)
    return h
def ctx(text,M,hits):
    out=[]
    for i in sorted(hits):
        j=i
        while j>i-2 and j>0 and not re.search(r'[.!?;:«»]',text[M[j-1].end():M[j].start()]):j-=1
        s=text[M[j].start():M[i].end()]
        if s.lower() not in [x.lower() for x in out]:out.append(s)
    return out[:7]
# listes de mots (une page par période, 6x15 mots)
LISTS={}
for per in range(1,6):
    ws=[re.sub(r'[….\s]+$','',l).strip() for l in mp[per+1].split('\n') if re.search(r'[….]$',l.strip())]
    if len(ws)!=90:print('ATTENTION liste période',per,len(ws))
    for w in range(6):LISTS[(per,w+1)]=ws[w*15:(w+1)*15]
weeks=[]
for pi,pg in enumerate(dp):
    if not pg.strip():continue
    per=pi//3+1
    blocks=re.split(r'(?m)^Mots\s*$',clean(pg))[1:]
    for bi,b in enumerate(blocks):
        wk=(pi%3)*2+bi+1
        i=b.index('Notions travaillées');box=join(b[:i]);rest=b[i:]
        rest,bil=re.split(r'(?m)^Bilan\s*$',rest,1)
        pr=re.split(r'\bD([123])\b',rest);before,t1,t2,t3=pr[0],pr[2],pr[4],pr[6]
        mh=re.search(r'Homophones\s*grammaticaux\s*\(([^)]*)\)',re.sub(r'\s+',' ',before+' '+t1))
        tail=before.split('Homophones')[-1]
        t1=re.sub(r'^\s*grammaticaux\s*\([^)]*\)\s*','',t1)
        if '(' in tail and ')' not in tail:t1=re.sub(r'^[^)]*\)\s*','',t1)
        hom=[];hs=set()
        for part in (mh.group(1) if mh else '').replace('\n',' ').split(','):
            ws_=[re.sub(r'\s*n’$','',x.strip()) for x in part.split('/') if x.strip()]
            if ws_:hom.append(' / '.join(ws_));hs|={x.lower() for x in ws_}
        L=[l for l in bil.strip().split('\n')]
        title=L[0].strip();L=L[1:]
        if L and L[0].strip()=='er':title+='er';L=L[1:]
        texts=[('D1',join(t1)),('D2',join(t2)),('D3',join(t3)),('Bilan',join('\n'.join(L)))]
        parts=re.split(r'(Noms|Verbes|Adjectifs|Mots invariables)\s*:',box)
        cat={parts[k]:[x.strip(' .') for x in re.split(r'\s+-\s+',parts[k+1].strip())] for k in range(1,len(parts),2)}
        mw=[m for e in LISTS[(per,wk)] for m in comp(e)]
        mv=[m for e in cat.get('Verbes',[]) for m in comp(e)]
        ma=[m for e in cat.get('Adjectifs',[]) for m in comp(e)]
        out=[]
        for k,tx in texts:
            M=list(TOK.finditer(tx));T=[m.group().lower() for m in M]
            hp,hv,ha=match(T,mw),match(T,mv),match(T,ma)
            tl=[];pos=0
            for idx,m in enumerate(M):
                if m.start()>pos:tl.append(tx[pos:m.start()])
                c=('p' if idx in hp else '')+('g' if T[idx] in hs else '')+('y' if idx in hv else '')+('b' if idx in ha else '')
                tl.append([m.group(),c]);pos=m.end()
            if pos<len(tx):tl.append(tx[pos:])
            out.append({'k':k,'t':tl})
        bt=texts[3][1];M=list(TOK.finditer(bt));T=[m.group().lower() for m in M]
        bar=[', '.join(LISTS[(per,wk)]).replace('(e)','(e)'),', '.join(ctx(bt,M,match(T,mv))),', '.join(ctx(bt,M,match(T,ma))),', '.join(hom)]
        weeks.append({'id':f'p{per}s{wk}','per':per,'wk':wk,'title':title,'texts':out,'bareme':bar})
print(len(weeks),'dictées')
for w in weeks[:2]+weeks[9:11]:print(w['id'],w['title'],'|',w['bareme'][1],'|',w['bareme'][2],'|',w['bareme'][3])
# PDF
def cut(src,a,b,name):
    o=W+'pdf/'+name+'.pdf';subprocess.run(['qpdf',g(src),'--pages','.',f'{a}-{b}','--',o],check=True)
    return {'n':name,'b':base64.b64encode(open(o,'rb').read()).decode()}
files={'dictees':[cut('Dictées-CM1-CM2-Fichier*',3*p-2,3*p,f'Dictées – Période {p}') for p in range(1,6)],
 'mots':[cut('Dictées-CM1-CM2-Mots*',1,2,'Mode d’emploi du livret')]+[cut('Dictées-CM1-CM2-Mots*',p+2,p+2,f'Mots à apprendre – Période {p}') for p in range(1,6)],
 'trous':[cut('Dictées-bilan*',2*p-1,2*p,f'Textes à trous – Période {p}') for p in range(1,6)]}
data=json.dumps({'weeks':weeks,'files':files},ensure_ascii=False,separators=(',',':'))
tpl=open(W+'tpl.html',encoding='utf8').read()
os.makedirs('/mnt/user-data/outputs',exist_ok=True)
open('/mnt/user-data/outputs/dictees.html','w',encoding='utf8').write(tpl.replace('__DATA__',data))
print(round(len(data)/1e6,2),'MB')
