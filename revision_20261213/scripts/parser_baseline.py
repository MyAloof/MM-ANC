"""Frozen bilingual keyword/slot baseline, prepared before external-set evaluation."""
import re
LOCATIONS=[('初始点',['初始点','起点','start','starting point']),('大门',['大门','door','entrance']),('苹果桌',['苹果桌','apple table']),('水瓶桌',['水瓶桌','bottle table']),('桌子',['桌子','桌','table'])]
OBJECTS=[('apple',['苹果','apple']),('bottle',['瓶子','水瓶','bottle']),('cup',['杯子','水杯','cup','mug'])]
def parse(text):
    s=text.lower();loc=next((n for n,ws in LOCATIONS if any(w in s for w in ws)),None)
    obj=next((n for n,ws in OBJECTS if any(w in s for w in ws)),None)
    detect=bool(re.search(r'检测|识别|寻找|找到|\b(find|detect|locate|identify)\b|look for',s))
    pick=bool(re.search(r'抓|拿|取|\b(pick|grab|take|fetch|retrieve|get)\b',s))
    seq=[]
    if loc:seq.append({'action':'NAVIGATE','target':loc})
    if (detect or pick) and obj:seq.append({'action':'DETECT','target':obj})
    if pick and obj:seq.append({'action':'PICK','target':obj})
    if (detect or pick) and not obj:return []
    return seq
