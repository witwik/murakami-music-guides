import csv,re,json
D='/mnt/project-files/murakami/absolutely-on-music/'
L={}
for l in open(D+'text/absolutely-on-music-numbered.txt',encoding='utf-8'):
    m=re.match(r'(\d+): ?(.*)',l.rstrip('\n'))
    if m: L[int(m.group(1))]=m.group(2)
# order: (line, regex, extra) extra: 'p' add previous sentence, 'n' add next
S={1:(138,r'1962 performance'),2:(191,r'Symphonie espagnole','n'),3:(198,r'Karajan and Gould','n'),4:(216,r'1959'),
5:(281,r'Rubinstein and Toscanini'),6:(331,r'Rudolf Serkin','n'),7:(344,r'Ninth'),8:(418,r'Afternoon of a Faun'),
9:(422,r'Benvenuto Cellini','n'),10:(424,r'Grande Messe'),11:(438,r'Bruckner Ninth','p'),12:(445,r'Poulenc'),
13:(489,r'Eroica'),14:(495,r'Immerseel'),15:(536,r'1982'),16:(601,r'Violin Concerto arranged'),17:(602,r'New Philharmonia'),
18:(618,r'Uchida','n'),19:(679,r'K\. 421'),20:(692,r'Carnegie Hall'),21:(761,r'Karajan and the Berlin'),
22:(789,r'Concerto for Orchestra'),23:(789,r'November Steps'),24:(797,r'Serenade for Strings','p'),25:(799,r'Verklärte Nacht'),
26:(815,r'the Fifth, and the First'),27:(816,r'Mullova'),28:(817,None),29:(819,r'Sibelius Fifth'),30:(819,r'Das Lied'),
31:(827,r'Elektra'),32:(900,r'Beethoven First Piano'),33:(906,r'Bacchanale'),34:(912,r'Firebird'),35:(948,r'Wozzeck'),
36:(981,r'Vivaldi and Telemann','p'),37:(981,r'Vivaldi and Telemann','p'),38:(991,r'nos\. 1 and 3'),39:(996,r'First Concerto','n'),
40:(1008,r'Mendelssohn'),41:(1008,r'Mendelssohn'),42:(1014,r'Pennario','n'),43:(1014,r'Burleske','p'),44:(1014,r'Browning'),
45:(1021,r'Honegger'),46:(1030,r'Turangal'),47:(1032,r'Oiseaux'),48:(1037,r'Rite of Spring'),49:(1067,r'Boston Symphony','n'),
50:(1089,r'Symphonie fantastique','n'),51:(1101,r'Boston recording','n'),52:(1147,r'Eugene Onegin'),
53:(1148,r'Pictures at an Exhibition'),54:(1148,r'Pictures at an Exhibition'),55:(1148,r'Pictures at an Exhibition'),56:(1148,r'Pictures at an Exhibition'),
57:(1148,r'Pictures at an Exhibition'),58:(1148,r'standard coupling'),59:(1148,r'standard coupling'),60:(1153,r'Choral Fantasy'),
61:(1257,r'Bruno Walter doing'),62:(1255,r'Mengelberg'),63:(1278,r'Fidelio'),64:(1286,r'Mahler Second'),
65:(1298,r'La Mer'),66:(1298,r'Tchaikovsky Fourth','n'),67:(1354,r'Mahler Eighth'),68:(1379,r'Pastoral'),
69:(1447,r'Seventh and the Third'),70:(1447,r'Seventh and the Third'),71:(1447,r'Sixth'),72:(1459,r'third movement'),
73:(1469,r'Lieder eines'),74:(1487,r'Beethoven Second'),75:(1495,r'Rosenkavalier'),76:(1509,r'Metamorphosen'),77:(1510,r'Zarathustra'),
78:(1618,r'Mahler Ninth','n'),79:(1632,r'Well-Tempered'),80:(1643,r'1987'),81:(1744,r'War Requiem'),
82:(1818,r'Harbor Town','n'),83:(1818,r'Harbor Town','n'),84:(1840,r'Rigoletto','p'),85:(1842,r'Don Giovanni'),86:(1847,r'Barber of Seville','n'),
87:(1842,r'Così fan tutte','n'),88:(1853,r'Idomeneo'),89:(1855,r'Falstaff'),90:(1855,r'Turandot'),91:(1855,r'Tosca'),92:(1855,r'Saint François'),
93:(1857,r'L’Enfant'),94:(1861,r'Pelléas'),95:(1874,r'Verdi Requiem'),96:(1874,r'Boris Godunov'),97:(1878,r'La Bohème'),
98:(1902,r'Wagner’s Ring'),99:(1903,r'Beethoven Fourth'),100:(1922,r'Panambi'),101:(1909,r'Estancia'),102:(1925,r'Brahms Second'),103:(1925,r'Brahms Second'),
104:(1946,r'Butterfly'),105:(1954,r'Tales of Hoffmann'),106:(1955,r'Manon Lescaut','n'),107:(1956,r'Jenufa'),108:(1956,r'Tannhäuser','n'),
109:(1964,r'Queen of Spades'),110:(1992,r'Oberon'),111:(1992,r'Oberon'),112:(2054,r'Divertimento K'),113:(2054,r'Divertimento K'),
114:(2065,None),115:(2066,None),116:(2067,None),117:(2068,None),118:(2069,None),119:(2070,None),120:(2071,None),121:(2073,r'Mendelssohn String Octet'),
122:(2127,r'Holberg','n'),123:(2127,r'Holberg','n'),124:(2129,r'Dvořák’s Serenade','n'),125:(2129,r'Hugo Wolf'),126:(2169,r'Dvořák quintet'),127:(2170,r'Schubert quintet')}
def sents(t):
    return re.split(r'(?<=[.!?…”\]])\s+(?=[A-Z“‘]|\[[A-Z])',t)
out={}
for k,v in S.items():
    ln,rx=v[0],v[1]; ex=v[2] if len(v)>2 else ''
    t=L[ln]; sp=''
    m=re.match(r'(OZAWA|MURAKAMI|Murakami note): ',t)
    if m: sp=m.group(1); t=t[m.end():]
    if rx is None: out[k]=(sp,t.strip(),ln); continue
    ss=sents(t); idx=[i for i,s in enumerate(ss) if re.search(rx,s)]
    if not idx: out[k]=('??',f'NOT FOUND {rx}',ln); continue
    i=idx[0]; a,b=i,i+1
    if 'p' in ex: a=max(0,i-1)
    if 'n' in ex: b=min(len(ss),i+2)
    out[k]=(sp,' '.join(ss[a:b]),ln)

for k in range(114,121): out[k]=('', 'Let me list here the pieces that I heard the students rehearsing … '+L[S[k][0]].strip(), S[k][0])
sp,q,ln=out[104]; out[104]=(sp,q.split('…When')[0]+'…',ln)
json.dump(out,open('/root/aom/q.json','w'),ensure_ascii=False,indent=0)
for k,(sp,q,ln) in out.items(): print(k,sp,'|',q[:330])
