"""Write web/review/centres.html: every centre with its 10 km circle and its airports, to check by eye.
Dev server only (http://localhost:5173/review/centres.html); it is not part of the built site."""
import csv
import json

from common import ROOT, cities

PAGE = """<!doctype html><meta charset="utf-8"><title>City centres to check</title>
<style>body{font:14px system-ui;margin:16px}#g{display:grid;grid-template-columns:repeat(auto-fill,300px);gap:14px}
.m{position:relative;width:300px;height:300px;overflow:hidden;background:#ddd}.m img{position:absolute;width:256px;height:256px}
.m i{position:absolute;border:2px solid #d0021b;border-radius:50%;box-sizing:border-box}.m b{position:absolute;left:146px;top:146px;width:8px;height:8px;background:#d0021b;border-radius:50%}
p{margin:4px 0 0}small{color:#444}</style>
<h1>City centres to check</h1><p>Red dot: the centre used. Circle: 10 km, the area nightlife and internet speed are measured in. Map © OpenStreetMap contributors.</p><div id="g"></div>
<script>const C=__DATA__;const q=new URLSearchParams(location.search),from=+(q.get('from')||0),n=+(q.get('n')||999);
const Z=11,g=document.getElementById('g');
for(const c of C.slice(from,from+n)){const w=256*2**Z,r=c.lat*Math.PI/180,x=(c.lon+180)/360*w,y=(1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*w;
const d=document.createElement('div'),m=document.createElement('div');m.className='m';const L=x-150,T=y-150;
for(let i=Math.floor(L/256);i<=Math.floor((L+299)/256);i++)for(let j=Math.floor(T/256);j<=Math.floor((T+299)/256);j++){const e=new Image();e.src=`https://tile.openstreetmap.org/${Z}/${i}/${j}.png`;e.style.left=i*256-L+'px';e.style.top=j*256-T+'px';m.append(e)}
const R=10000/(40075016*Math.cos(r)/w),o=document.createElement('i');o.style.cssText=`left:${150-R}px;top:${150-R}px;width:${2*R}px;height:${2*R}px`;m.append(o,document.createElement('b'));
const p=document.createElement('p');p.textContent=`${c.name}, ${c.country}`;const s=document.createElement('small');s.textContent=c.airports;d.append(m,p,s);g.append(d)}</script>"""


def main():
    with open(ROOT / "pipeline" / "airports.csv", encoding="utf-8") as f:
        names = {r["code"]: r["name"] for r in csv.DictReader(f)}
    data = [dict(name=c["name"], country=c["country"], lat=c["lat"], lon=c["lon"],
                 airports=", ".join(f"{a} {names[a]}" for a in c["airports"])) for c in cities()]
    out = ROOT / "web" / "review"
    out.mkdir(exist_ok=True)
    (out / "centres.html").write_text(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")


if __name__ == "__main__":
    main()
