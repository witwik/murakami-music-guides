import csv,json,re,urllib.parse
exec(open('/root/aom/ctx.py').read())
Q=json.load(open('/root/aom/q.json'))
D='/mnt/project-files/murakami/absolutely-on-music/'
rows=list(csv.DictReader(open(D+'guide-list.tsv',encoding='utf-8'),delimiter='\t'))
CAT={'exact recording (played in the book)':('exact','Played in the conversation'),
'exact recording (named in the book)':('exact','Named in the conversation'),
'alternative interpretation (another version the book plays or names)':('alt','Another version they play or name'),
'performer named, recording not identified':('perf','Performer named, recording not identified'),
'no specific recording named':('open','')}
NOTE={
21:"The book doesn't say which Karajan recording they played. The player is his 1987 Berlin recording, chosen by us.",
45:"Ozawa's 1966 recording isn't on Spotify. The player is his 1989 recording with the Orchestre National de France.",
22:"First named here as Saito Kinen repertoire. Later Murakami lists Ozawa's 1969 Chicago recording, which is the one linked.",
23:"First named here as Saito Kinen repertoire. Later Ozawa says he recorded it in Toronto in 1967, which is the recording meant. That one isn't on Spotify; the player is his 1989 Saito Kinen recording.",
4:"The book doesn't rank the versions of this concerto. Murakami calls this one a long-time favourite; the Uchida recording below draws the strongest reaction from both of them.",
18:"The book doesn't rank the versions of this concerto. Murakami calls the Gould and Bernstein recording above a long-time favourite; this is the one both react to most.",
20:"The released CD is edited. In the book they also compare unedited takes, which aren't commercially available.",
34:"The book's story is about an encore. Ozawa's 1969 Boston recording, named later in the book, is the one linked.",
36:"The book says only “concertos by Vivaldi and Telemann”. The exact concerto comes from the LP's track listing, not the text.",
37:"The book says only “concertos by Vivaldi and Telemann”. The exact concerto comes from the LP's track listing, not the text.",
47:"Ozawa says he recorded it in Toronto, but no matching release has been found.",
78:"Karajan recorded this symphony twice with Berlin, in 1979 and 1982. The book doesn't say which one they mean, so neither is linked.",
82:"The book doesn't say which recording was on the cassette. The link is Mori's original single.",
83:"The book doesn't say which recording was on the cassette. The link is Fuji's original single.",
100:"Named only in Murakami's own note on Estancia.",
}
SEC_INTRO={
'First Conversation':"16 November 2010, at Murakami's home in Kanagawa. They pull records off the shelves, centred on Beethoven's Third Piano Concerto.",
'Interlude 1':"Ozawa on record collectors, and Murakami on his own collecting.",
'Second Conversation':"13 January 2011, Tokyo. Ozawa's comeback concerts with the Saito Kinen Orchestra at Carnegie Hall.",
'Third Conversation':"January and February 2011, Tokyo. Ozawa's apprentice years with Bernstein and his 1960s recordings.",
'Fourth Conversation':"22 February 2011, Tokyo. Mahler, with scores open.",
'Interlude 4':"What Ozawa listens to besides classical music.",
'Fifth Conversation':"29 March 2011, Honolulu, eighteen days after the Tōhoku earthquake. Opera.",
'In a Little Swiss Town':"Murakami's account of the Seiji Ozawa International Academy Switzerland, summer 2011.",
'Sixth Conversation':"4 July 2011, on the train from Geneva to Paris. Teaching young musicians.",
}
def surname(c):
    if c=='Richard Strauss': return 'Richard Strauss'
    c=c.replace('Ludwig van ','').replace('Wolfgang Amadeus ','').replace('Pyotr Ilyich ','').replace('Johann Sebastian ','').replace('Carl Maria von ','')
    return c.split()[-1] if c else c
def perf(p):
    p=re.sub(r'\s*\((?:named|planned|recalled)[^)]*\)','',p)
    return ', '.join(x.strip() for x in p.split(';') if x.strip())
sections=[];cur=None
for r in rows:
    o=int(r['order']); st,how=CAT[r['category']]
    name=r['section']+(': '+r['section_subtitle'] if r['section_subtitle'] else '')
    if not cur or cur['_k']!=r['section']:
        cur={'_k':r['section'],'name':name,'short':r['section'].replace(' Conversation',' conv.') if False else r['section'],'when':SEC_INTRO.get(r['section'],''),'tracks':[]}
        sections.append(cur)
    comp=surname(r['composer']); work=r['work']
    title=f"{comp}: {work}" if comp else work
    mv=re.sub(r'\s*\((?:main focus|especially|listening begins|comparison|masterclass focus)\)','',r['movement']) if r['movement'] not in ('','—') else ''
    by=perf(r['performers']) if st in ('exact','alt','perf') else ''
    yr=r['year_or_label'] if st in ('exact','alt','perf') and r['year_or_label'] not in ('','—') else ''
    mv=re.sub(r'\s*\(6\)|; IV\. finale horn instruction also discussed','',mv)
    if o==86: mv=''
    if mv in ('Movement unspecified','No specific movement or suite identified'): mv=''
    work=work.replace(' (Books unspecified)','').replace('Unfinished; sometimes numbered 7','Unfinished')
    title=f"{comp}: {work}" if comp else work
    by={45:'Seiji Ozawa',47:'Seiji Ozawa'}.get(o,by)
    if o==78: yr=''
    yr=yr.replace(' (catalogue)','').replace(' according to book',' (date given in the book)')
    if o==2: how='Murakami finds his copy'
    where=' · '.join(x for x in [mv,yr,how] if x)
    sp,q,ln=Q[str(o)]
    if o in range(53,60): sp='MURAKAMI'
    lab={'OZAWA':'Ozawa: ','MURAKAMI':'Murakami: ','Murakami note':'Murakami’s note: '}.get(sp,'')
    links=[]
    am=r['apple_music'].strip()
    if st in ('exact','alt') and am.startswith('http'):
        links=[('Apple Music',am)]
        label='This recording:'
    else:
        qry=f"{r['composer']} {work}" + (f" {r['performers'].split(';')[0]}" if st in ('exact','alt','perf') else '')
        qry=re.sub(r'\(.*?\)','',qry)
        links=[('Spotify','https://open.spotify.com/search/'+urllib.parse.quote(qry)),('Apple Music','https://music.apple.com/search?term='+urllib.parse.quote(qry))]
        label='Search for a recording:' if st in ('open','perf') else 'Search for this recording:'
    t={'n':str(o),'title':title,'by':by,'where':where,'ctx':C[o],'q':lab+q,'status':st,'links':links,'linksLabel':label}
    t['_tab']={'exact recording (played in the book)':'p','alternative interpretation (another version the book plays or names)':'p','exact recording (named in the book)':'n','performer named, recording not identified':'n'}.get(r['category'],'m')
    m=r.get('spotify_match','').strip().lower()
    if r['spotify_id']: t['sid']=r['spotify_id']
    if m=='stand-in':
        if o==21: t['status']='perf'
        else: t['status']='missing'
    elif m=='not found':
        t['status']='missing'
        NOTE.setdefault(o,"This recording isn't on Spotify, so there's no player.")
    if o in NOTE: t['stand']=NOTE[o]
    cur['tracks'].append(t)
for s in sections: s.pop('_k')
TABS=[("Played","absolutely-on-music-played",lambda t:t['_tab']=='p'),
      ("Named","absolutely-on-music-named",lambda t:t['_tab']=='n'),
      ("Mentioned","absolutely-on-music-mentioned",lambda t:t['_tab']=='m')]
PL={"absolutely-on-music-played":"https://open.spotify.com/playlist/2aTpawUG70ZkMWyUaRW0q7","absolutely-on-music-named":"https://open.spotify.com/playlist/0KKGyTjqeskvxU7EXX2a9e"}
parts=[]
for label,slug,f in TABS:
    secs=[]
    n=0
    for s0 in sections:
        tr=[dict(t) for t in s0['tracks'] if f(t)]
        if not tr: continue
        for t in tr:
            n+=1; t['n']=str(n); t.pop('_tab',None)
            t['where']=t['where'].replace(' · Played in the conversation','').replace('Played in the conversation','').replace(' · Named in the conversation','').replace('Named in the conversation','').replace(' · Another version they play or name','').replace('Another version they play or name','')
        secs.append(dict(s0,tracks=tr))
    parts.append((label,slug,n,secs))
tot=sum(p[2] for p in parts); assert tot==len(rows),tot
tabs=[["Intro","absolutely-on-music",""]]+[[l,sl,n] for l,sl,n,_ in parts]
INTRO="Not a novel but six conversations between Murakami and the conductor Seiji Ozawa, recorded in 2010 and 2011 while Ozawa was recovering from cancer surgery, with interludes and an account of Ozawa's summer academy in Switzerland. They play records, argue about tempos and phrasing, and talk about Bernstein, Karajan, Mahler and opera."
NOTES={"absolutely-on-music-played":"The records they put on during the conversations, plus the other versions they compare, in the order they come up.",
"absolutely-on-music-named":"Recordings the book names but they don't play, in the order they come up. Many are Ozawa's own from the 1960s.",
"absolutely-on-music-mentioned":"Works the book names with no particular recording, so there's no player: choose any version. Tap a title for where it comes up and the line from the book."}
LEG={"absolutely-on-music-played":[["exact","The book identifies the performers and the recording."],["alt","Another recording of the same work that they also play or name."],["perf","The book names the performer but not which recording."],["missing","The recording the book names isn't on Spotify. Each entry says what, if anything, plays instead."]],
"absolutely-on-music-named":[["exact","The book identifies the performers and the recording."],["perf","The book names the performer but not which recording."],["missing","The recording the book names isn't on Spotify. Each entry says what, if anything, plays instead."]],
"absolutely-on-music-mentioned":None}
DESC={"absolutely-on-music-played":"The records they put on, and the other versions they compare. Playlist and players.",
"absolutely-on-music-named":"Recordings the book names but they don't play, many of them Ozawa's own. Playlist and players.",
"absolutely-on-music-mentioned":"Works named with no particular recording, one line each. No playlist."}
base={"title":"Absolutely on Music","year":2016,"translator":"Jay Rubin","kind":"Conversations",
    "authors":"Haruki Murakami and Seiji Ozawa","kicker":"Conversations with Seiji Ozawa · a reader's guide",
    "meta":f"{tot} works and recordings","cardMeta":f"{tot} works and recordings","coverKey":"21","spotify":"","tabs":tabs,"dropped":[]}
json.dump(dict(base,slug="absolutely-on-music",intro=INTRO,orderNote="The music is in three parts. Each keeps the order of the book, conversation by conversation.",
    parts=[[l,sl,n,DESC[sl]] for l,sl,n,_ in parts],sections=[]),open('/home/user/murakami-music-guides/build/data/guides/21.json','w'),ensure_ascii=False,indent=1)
for i,(label,slug,n,secs) in enumerate(parts):
    g=dict(base,slug=slug,spotify=PL.get(slug,''),playerNote="Starting any player pauses whatever else was playing. A few recordings the book names aren't on Spotify; those entries say so." if slug in PL else '',orderNote=NOTES[slug],legend=LEG[slug],compact=slug.endswith('mentioned'),hidden=True,noCover=True,sections=secs)
    json.dump(g,open(f'/home/user/murakami-music-guides/build/data/guides/{22+i}.json','w'),ensure_ascii=False,indent=1)
print(tabs)
