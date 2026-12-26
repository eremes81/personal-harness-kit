import json,sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p=sys.argv[1]; mode=sys.argv[2]
n=0
for line in open(p,encoding='utf-8'):
    try: d=json.loads(line)
    except: continue
    t=d.get('type'); ts=d.get('timestamp','')[:19]
    m=d.get('message',{})
    if not isinstance(m,dict): continue
    c=m.get('content')
    if t=='user' and mode in('user','all'):
        if isinstance(c,str): txt=c
        elif isinstance(c,list):
            txt=' '.join(x.get('text','') for x in c if x.get('type')=='text')
        else: continue
        if not txt.strip() or txt.startswith('<') and 'tool_result' in txt: continue
        if 'tool_result' in str(c)[:50] and isinstance(c,list) and c[0].get('type')=='tool_result': continue
        print(f"[{ts}] USER: {txt[:600].replace(chr(10),' ')}")
    if t=='assistant' and mode in('asst','all'):
        if isinstance(c,list):
            txt=' '.join(x.get('text','') for x in c if x.get('type')=='text')
            tools=[x.get('name') for x in c if x.get('type')=='tool_use']
            if txt.strip(): print(f"[{ts}] ASST: {txt[:400].replace(chr(10),' ')}")
            elif tools: print(f"[{ts}] TOOL: {tools}")
