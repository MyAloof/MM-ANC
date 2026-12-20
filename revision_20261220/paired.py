"""Paired, user-visible evaluation. A language rejection remains in the denominator."""
from project import *
import delivery,random,json,time,parser_baseline
HERE=Path(__file__).resolve().parent
GROUPS=[
 ('zh','apple',['请到桌子旁拿个苹果回来','桌上的苹果请帮我抓起来','麻烦你从桌子上取一个苹果','我想要苹果，去桌子那儿帮我拿一下','请把桌上的苹果递给我']),
 ('zh','bottle',['去桌子边拿个水瓶回来吧','帮忙抓起桌上的那个水瓶','可以从桌子上取一个瓶子吗','我想要水瓶，麻烦去桌子那边拿一下','请把桌上的水瓶递给我']),
 ('en','apple',['Could you pick up an apple from the table?','Get the apple that is on the table.','Please retrieve one apple from the table for me.','I need an apple. Can you grab it from the table?','Bring me the apple on the table, please.']),
 ('en','bottle',['Would you pick up the bottle from the table?','Get the bottle that is on the table.','Please retrieve one bottle from the table for me.','I need a bottle. Can you grab it from the table?','Bring me the bottle on the table, please.'])]
NEG=['请从桌子上拿一只杯子','去桌边取一个橙子给我','Please pick up the mug from the table.','Get an orange from the table.']
class Rules:
 def generate(self,s):
  a=parser_baseline.parse(s)
  return a,json.dumps(a,ensure_ascii=False),[],0
def design():
 rng=random.Random(2026122001)
 cases=[]
 old={v['instruction'] for v in json.loads((ROOT/'revision_20261213/data/coordination_instructions.json').read_text())}
 slots=[-.11,-.07,.07,.11]*5;rng.shuffle(slots)
 for j,(lang,obj,lines) in enumerate(GROUPS):
  wide=[True,False]*2+[j in (0,3)];rng.shuffle(wide)
  for h,(cmd,far) in enumerate(zip(lines,wide)):
   assert cmd not in old
   dx=rng.choice([-1,1])*rng.uniform(*((.034,.052) if far else (.001,.030)))
   dy=rng.choice([-1,1])*rng.uniform(*((.0055,.0095) if far else (.0001,.0045)))
   cases.append(dict(case=f'C{len(cases)+1:02}',lang=lang,command=cmd,expected=obj,dx=dx,dy=dy,offset=slots.pop(),layout='extended' if far else 'inner',wording='transfer' if h==4 else 'pickup'))
 assert len(set(c['command'] for c in cases))==20
 rng.shuffle(cases)
 order=[0,1]*10;rng.shuffle(order)
 return [dict(c,condition=a) for c,k in zip(cases,order) for a in ['qwen','rule'][::1-2*k]]
def source_set():
 src=sources()
 for f in ['delivery.py','haul.py','viewport.py','delivery_motion.cc','live_vision.py','vision_panel.cc','delivery.rviz','delivery_audit.py']:
  src['live_mmanc/'+f]=sha(DIR/f)
 for f in [HERE/'paired.py',HERE/'review_ui.py',HERE/'start.sh',ROOT/'revision_20261213/scripts/parser_baseline.py']:
  src[str(f.relative_to(ROOT))]=sha(f)
 return src
def action(S,mode):
 if mode=='audit':
  import paired_audit,importlib
  importlib.reload(paired_audit);paired_audit.check(HERE/'pairs',S,S.note);return
 plan=design();delivery.start(S);S.check()
 folder=HERE/'pairs';folder.mkdir()
 doc=dict(seed=2026122001,plan=plan,sources=source_set(),world=S.world_hash,model=S.bot.meta,python=sys.version,negative_control=NEG,
  primary='Within-case difference in complete deliveries per 20 distinct commands per parser, two-sided exact discordance test. Include all dispatch failures. No retries. Use unchanged delivery.validate.',
  secondary='Accepted 3-action requests; describe 10 inner vs 10 extended locations. Four unavailable requests tested through the common vocabulary guard only, never actuated. No score-based retuning.')
 (folder/'design.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))
 Q=S.bot;note=S.note;rules=Rules()
 count=dict(qwen=0,rule=0)
 try:
  for k,v in enumerate(plan,1):
   S.check();a=v['condition'];S.bot=Q if a=='qwen' else rules
   S.note=note if a=='qwen' else lambda t:note(t.replace('Qwen 7B','Frozen rule'))
   note(f"{k:02}/40  {v['case']}  {a}  "+v['command'])
   if a=='rule':S.preview.reset()
   m=delivery.trial(S,v,folder/('%03d'%k),False)
   count[a]+=int(m['result']['ok']);note(f'{k}/40   completed cycles  {count}')
  neg=[]
  for s in NEG:
   for a,b in [('qwen',Q),('rule',rules)]:
    S.check()
    seq,raw,tokens,stop=b.generate(s)
    try:
     obj=delivery.pickup.meaning(seq);accepted=len(seq)==3
    except ValueError:accepted=False
    note(f'{a}  {s}  dispatch eligible={accepted}')
    neg.append(dict(command=s,condition=a,output=seq,raw=raw,accepted=accepted))
  (folder/'guard.json').write_text(json.dumps(neg,ensure_ascii=False,indent=2))
  (folder/'COMPLETE').write_text(str(len(plan)))
 finally:S.bot=Q;S.note=note
