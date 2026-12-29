import json
from ortak import *
AD={v["kod"]:v["ad"] for v in json.loads((VERI/"ozet.json").read_text(encoding="utf-8")).values()}
S=[json.loads(f.read_text()) for f in sorted((VERI/"kiyas").glob("*.json"))]; D=[s for s in S if s["osm"]]; n=sum(s["osm"] for s in D)
print("il",len(S),"OSM agaci",n,"OSM'siz il",[s["il"] for s in S if not s["osm"]])
for v in("v1","v2"):
    print(v,"nokta",sum(s[v]["nokta"] for s in S),"bina ici ort",round(sum(s[v]["bina_ici"]*s[v]["nokta"] for s in S)/sum(s[v]["nokta"] for s in S),3),{m:round(sum(s[v][m]*s["osm"] for s in D)/n,3) for m in("e3","s3","e5","s5","e10","s10")},"il ortalamasi e5/s5",round(sum(s[v]["e5"] for s in D)/len(D),3),round(sum(s[v]["s5"] for s in D)/len(D),3))
Y=[s for s in D if s["osm"]>=100 and s["kume"]>=5]
kes=lambda s:s["net_aralik"]
print(">=100 agacli il",len(Y),"net daha iyi",sum(s["net_fark"]>0 for s in Y),"kesin iyi",sum(kes(s)[0]>0 for s in Y),"kesin kotu",[AD[s["il"]] for s in Y if kes(s)[1]<0])
print("net fark <=0 olan butun iller:")
for s in sorted(D,key=lambda s:s["net_fark"]):
    if s["net_fark"]<=0.01: print(" ",AD[s["il"]],"osm",s["osm"],"v1",s["v1"]["e5"],s["v1"]["s5"],"v2",s["v2"]["e5"],s["v2"]["s5"],"net",s["net_fark"],s["net_aralik"])
print("en cok kazanan:",[(AD[s["il"]],s["osm"],s["v1"]["e5"],s["v2"]["e5"],s["net_fark"]) for s in sorted(Y,key=lambda s:-s["net_fark"])[:6]])
print("buyukler:"); 
for k in("34","06","35","07","10","41","54","16"):
    s=next(x for x in S if x["il"]==k); print(" ",AD[k],s["osm"],s["v1"]["nokta"],s["v2"]["nokta"],"5m",s["v1"]["e5"],s["v1"]["s5"],"->",s["v2"]["e5"],s["v2"]["s5"],"net",s["net_fark"],s["net_aralik"])
r=sorted((s["v2"]["nokta"]/s["v1"]["nokta"],AD[s["il"]]) for s in S); print("nokta orani",[(round(a,2),b) for a,b in r[:4]+r[-4:]])
b=sorted((s["v2"]["bina_ici"],AD[s["il"]]) for s in S)[-5:]; print("bina ici en yuksek",b)
o=[s["boy_ortak"] for s in D if "boy_ortak" in s]; N=sum(x["n"] for x in o); print("ortak boy",N,"v1",round(sum(x["v1"]*x["n"] for x in o)/N,2),"v2",round(sum(x["v2"]*x["n"] for x in o)/N,2))
