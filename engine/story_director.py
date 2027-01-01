import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ENV = ['living_room','classroom','street','park','office','restaurant','bedroom','gaming_room']
EMOTIONS = ['neutral','happy','sad','angry','surprised','confused']
ACTIONS = ['idle','talk','gesture','nod']
CAMERAS = [
    "auto",
    "wide",
    "medium",
    "close_up",
    "reaction",
    "ots",
    "side",
    "rear"
]
SCHEMA = {'type':'object','additionalProperties':False,'required':['title','environment','dialogue'],'properties':{'title':{'type':'string'},'environment':{'type':'string','enum':ENV},'dialogue':{'type':'array','minItems':3,'maxItems':5,'items':{'type':'object','additionalProperties':False,'required':['speaker','text','emotion','action','camera'],'properties':{'speaker':{'type':'string','enum':['A','B']},'text':{'type':'string'},'emotion':{'type':'string','enum':EMOTIONS},'action':{'type':'string','enum':ACTIONS},'camera':{'type':'string','enum':CAMERAS}}}}}}

def validate(data):
    if not isinstance(data,dict) or not isinstance(data.get('title'),str) or not data['title'].strip() or data.get('environment') not in ENV:
        raise ValueError('Invalid title or environment')
    lines=data.get('dialogue')
    if not isinstance(lines,list) or not 3<=len(lines)<=5: raise ValueError('Expected 3 to 5 lines')
    for line in lines:
        if not isinstance(line,dict): raise ValueError('Invalid dialogue line')
        for key,allowed in [('speaker',['A','B']),('emotion',EMOTIONS),('action',ACTIONS),('camera',CAMERAS)]:
            if line.get(key) not in allowed: raise ValueError('Invalid '+key)
        if not isinstance(line.get('text'),str) or not line['text'].strip() or len(line['text'].split())>12: raise ValueError('Invalid or long dialogue')
    if {x['speaker'] for x in lines}!={'A','B'}: raise ValueError('Both speakers required')
    if any(a['speaker']==b['speaker'] for a,b in zip(lines,lines[1:])): raise ValueError('Speakers must alternate')
    if sum(len(x['text'].split()) for x in lines)>30: raise ValueError('Dialogue exceeds 30 words')
    return data

def generate(prompt,model):
    system=('You direct short English comedy cartoons. Return only JSON matching the schema. '
            'Use 3 to 5 alternating lines by A and B, at most 30 spoken words total and 12 per line. '
            'Start with a hook and finish with a surprising punchline. No stage directions in spoken text. '
            'Characters stand in place. Choose one supported environment. Emotion, action and camera are planning hints.')
    error=''
    for attempt in range(3):
        payload={'model':model,'stream':False,'format':SCHEMA,'messages':[{'role':'system','content':system},{'role':'user','content':prompt+('\nCorrect previous validation error: '+error if error else '')}],'options':{'temperature':0.5,'num_predict':700}}
        req=Request('http://localhost:11434/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=180) as response: result=json.load(response)
        try: return validate(json.loads(result['message']['content']))
        except (ValueError,KeyError,TypeError) as exc: error=str(exc)
    raise RuntimeError('Model failed validation after three attempts: '+error)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--prompt',required=True); p.add_argument('--model',default='qwen2.5:7b'); args=p.parse_args()
    story=generate(args.prompt,args.model)
    out=ROOT/'outputs'/'stories'/'story.json'; out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(story,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(story,indent=2,ensure_ascii=True)); print('STORY DIRECTOR SUCCESS:',out)

if __name__=='__main__': main()
