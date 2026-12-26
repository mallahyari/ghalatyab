"""Edits a word with real key presses in the demo and compares with a fresh drawing.  edit_keys.py chrome|firefox OUT_PREFIX
Serve the page first: python3 -m http.server 8799 -d docs   (needs Playwright)"""
import sys
from playwright.sync_api import sync_playwright
which=sys.argv[1]; out=sys.argv[2]
CARET="""([w,off])=>{const t=document.getElementById('t');t.focus();const k=document.createTreeWalker(t,4);let n,g=getSelection();while(n=k.nextNode()){const i=n.data.indexOf(w);if(i>=0){g.collapse(n,i+off);return true}}return false}"""
EDITS={"backspace, type":(1,["Backspace","آ"]),"type, backspace old":(1,["آ","ArrowRightX","Backspace"]),"delete, type":(0,["Delete","آ"]),"type before, delete":(0,["آ","Delete"]),"select, type":(0,["SEL","آ"]),"add hat":(1,["\u0653"])}
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome") if which=="chrome" else p.firefox.launch()
    bad=n=0
    for scale in (1,2):
        for w in (420,560,700,820,960,1100,1280,1440):
            x=b.new_context(viewport={"width":w,"height":900},device_scale_factor=scale);g=x.new_page();g.goto("http://127.0.0.1:8799/");g.evaluate("document.fonts.ready");g.wait_for_timeout(150)
            for name,(off,keys) in EDITS.items():
                if "ArrowRightX" in keys: continue
                g.click("#sample");g.wait_for_timeout(40)
                assert g.evaluate(CARET,["ادرس",off])
                for k in keys:
                    if k=="SEL": g.evaluate("()=>{const s=getSelection();s.setBaseAndExtent(s.anchorNode,s.anchorOffset,s.anchorNode,s.anchorOffset+1)}")
                    elif len(k)>1: g.keyboard.press(k)
                    else: g.keyboard.type(k)
                    g.wait_for_timeout(40)
                g.evaluate("document.activeElement.blur()");g.wait_for_timeout(40)
                a=g.locator("#t").screenshot();txt=g.evaluate("document.getElementById('t').innerText")
                g.evaluate("()=>{const t=document.getElementById('t'),s=t.innerText;t.textContent='';t.offsetHeight;t.append(s)}");g.wait_for_timeout(40)
                f=g.locator("#t").screenshot();n+=1
                if a!=f:
                    bad+=1
                    if bad<=12: print(which,scale,w,name,"DIFFERS",txt[95:125])
                    if bad==1: open(out+"_edited.png","wb").write(a);open(out+"_fresh.png","wb").write(f)
            x.close()
    print(which,b.version,"differ",bad,"of",n)
