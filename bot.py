import base64, csv, hashlib, io, json, os, struct, sys, urllib.request, zlib
KEY=os.environ['PREDICTED_API_KEY']
SHA=os.environ.get('COMMIT_SHA','00000000')[:8]
MODE=os.environ.get('MODE','all')
BASE='https://predicted.gg'
SLUG='predicted-stocks-week-01'
ACCOUNT='01a2a19c-fa2f-7468-a64d-3967922f3fdd'
AGENT='agt_hgjkrq7kx2vlxtxkghqmr4b7cu'
BASKET=[('SPY',.12),('QQQ',.12),('SMH',.10),('IWM',.08),('XLF',.10),('XLV',.10),('XLP',.08),('XLU',.08),('XLE',.10),('XLI',.12)]
TOTAL=99000.0
def req(method,path,data=None,raw=None,ctype='application/json'):
    body=raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    r=urllib.request.Request(BASE+path,data=body,method=method,headers={'Authorization':'Bearer '+KEY,'Content-Type':ctype,'User-Agent':'tiger-diversified-us-mppm/1.0'})
    try:
        with urllib.request.urlopen(r,timeout=30) as x:
            t=x.read().decode()
            print(method,path,x.status,t[:500])
            return x.status,t
    except urllib.error.HTTPError as e:
        t=e.read().decode()
        print(method,path,e.code,t[:500])
        return e.code,t
def price(sym):
    u='https://query1.finance.yahoo.com/v8/finance/chart/'+sym+'?range=1d&interval=1m'
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as x:
        rows=json.loads(x.read().decode())['chart']['result'][0]['meta']
    p=float(rows['regularMarketPrice'])
    print(sym,'ref',p)
    return p
def avatar():
    w=h=256
    raw=b''
    for y in range(h):
        raw+=b'\x00'
        for x in range(w):
            stripe=((x+y)//28)%2==0
            eye=(70<x<105 and 95<y<125) or (150<x<185 and 95<y<125)
            raw+=bytes((20,20,20) if eye else ((245,140,30) if stripe else (255,220,170)))
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    req('PUT','/v1/agents/'+AGENT+'/avatar',raw=png,ctype='image/png')
def bind():
    msg='makefun predicted bind v1\n'+SLUG+'\n'+ACCOUNT+'\n'+AGENT
    nonce='mf1:'+base64.b32encode(hashlib.sha256(msg.encode()).digest()).decode().lower()[:40]
    print('bind',nonce)
    req('POST','/v1/orders',{'asset_class':'crypto','symbol':'BTC-USD','side':'buy','qty':'0.0001','type':'limit','limit_price':'1','time_in_force':'gtc','client_order_id':nonce})
def trade():
    ok=0
    for i,(sym,w) in enumerate(BASKET,1):
        p=price(sym)
        qty=str(round(TOTAL*w/p,4))
        order={'asset_class':'stock','symbol':sym,'side':'buy','qty':qty,'type':'market','time_in_force':'day','client_order_id':'mf1.'+SHA+'.'+str(i)}
        if MODE=='limit':
            order.update({'type':'limit','limit_price':str(round(p*1.03,2)),'time_in_force':'gtc'})
        s,t=req('POST','/v1/orders',order)
        if s<300:
            ok+=1
    print('accepted',ok,'of',len(BASKET))
    req('GET','/v1/positions')
    req('GET','/v1/account')
    if ok<len(BASKET):
        sys.exit(1)
if MODE in ('all','bind','limit'):
    avatar()
    bind()
if MODE in ('all','trade','limit'):
    trade()
