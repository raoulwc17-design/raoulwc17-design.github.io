from PIL import Image, ImageDraw, ImageFont
import re, os, sys, json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G="/usr/share/fonts/truetype/google-fonts/"
def lora(sz,w=650):
    f=ImageFont.truetype(G+"Lora-Variable.ttf",sz)
    try:f.set_variation_by_axes([w])
    except Exception:pass
    return f
pop=lambda sz,w="Medium":ImageFont.truetype(G+f"Poppins-{w}.ttf",sz)
PAL={"Skincare":("#F6E3DC","#C9786A"),"Makeup":("#F3DDE6","#B5577C"),"Hair":("#EFE4D3","#9C7046"),"Nails":("#F4E1E4","#B04A68"),
"Home":("#E3ECE6","#4F7A62"),"Wellness":("#E4E6F3","#5B64A8"),"Self-care":("#F1E6F2","#8C5A93"),"Fashion":("#F4EBDD","#A3713A"),
"Gift ideas":("#F6E4E0","#B5473C"),"Deals":("#FBE7D6","#D13A26")}
INK="#2B2326"
slug=lambda c:re.sub(r"[^a-z0-9]+","-",c.lower().replace("&","and")).strip("-")
def wrap(d,text,font,maxw):
    words=text.split();lines=[];cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if d.textlength(t,font=font)<=maxw:cur=t
        else:lines.append(cur);cur=w
    lines.append(cur);return lines
def pin(p,out):
    bg,acc=PAL[p["category"]];W,H=1000,1500
    im=Image.new("RGB",(W,H),bg)
    cv=Image.open(os.path.join(ROOT,"covers",slug(p["category"])+".jpg")).resize((1000,667))
    im.paste(cv,(0,0));d=ImageDraw.Draw(im)
    d.rounded_rectangle((60,60,60+d.textlength(p["category"].upper(),font=pop(28,"Bold"))+48,118),radius=29,fill="white")
    d.text((84,89),p["category"].upper(),font=pop(28,"Bold"),fill=acc,anchor="lm")
    y=730
    d.text((80,y),p.get("kicker","Worth a look"),font=pop(32,"Medium"),fill=acc);y+=70
    tf=lora(74);lines=wrap(d,p["title"],tf,840)
    if len(lines)>3: tf=lora(62);lines=wrap(d,p["title"],tf,840)
    for ln in lines: d.text((80,y),ln,font=tf,fill=INK);y+=tf.size+14
    y+=18;bf=pop(34,"Regular")
    for ln in wrap(d,p["blurb"],bf,840)[:4]: d.text((80,y),ln,font=bf,fill="#4A3F43");y+=50
    by=H-170
    d.rounded_rectangle((80,by,540,by+92),radius=46,fill=acc)
    d.text((310,by+46),"Shop on Amazon" if p["category"]!="Deals" else "See the deals",font=pop(34,"Bold"),fill="white",anchor="mm")
    d.text((W-80,by+46),"#ad",font=pop(28,"Medium"),fill="#6B5E62",anchor="rm")
    im.save(out,quality=88,optimize=True)

PAL.setdefault("Tech & Gadgets",("#E6EAF0","#3E5C7A"));PAL.setdefault("Gaming",("#E6E3F0","#5B4A9A"))
if __name__=="__main__":
    # usage: python3 tools/make_pin.py '<product json>' "<kicker>" out.jpg
    p=json.loads(sys.argv[1]);p["kicker"]=sys.argv[2];pin(p,sys.argv[3])
