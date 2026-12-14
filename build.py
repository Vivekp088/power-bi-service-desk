"""Generate synthetic tickets and a self-contained Power BI Project."""
from pathlib import Path
import json, csv, random, base64
from datetime import date, timedelta

BASE = Path(__file__).resolve().parent
REPORT = 'ServiceDesk.Report'
MODEL = 'ServiceDesk.SemanticModel'
SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/item/'
DEF = SCHEMA + 'report/definition/'


def write(path, obj):
    file = BASE / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')


def generate():
    rng = random.Random(42)
    headers = ['TicketID','OpenedMonth','Queue','Priority','Status','Hours','TargetHours','Reopened']
    with (BASE / 'tickets.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(headers)
        for i in range(600):
            day = date(2026,1,1) + timedelta(days=rng.randrange(181))
            queue = rng.choice(['Identity','Devices','Connectivity','Applications'])
            priority = rng.choice(['P1','P2','P2','P3','P3','P3'])
            target = {'P1':4,'P2':12,'P3':24}[priority]
            closed = rng.random() > (0.22 if day.month == 6 else 0.07)
            hours = rng.randint(1, target + (10 if queue == 'Devices' else 3)) if closed else ''
            writer.writerow([i+1,day.strftime('%Y-%m'),queue,priority,
                             'Resolved' if closed else 'Open',hours,target,
                             int(closed and rng.random()<0.09)])
    return headers


def model(headers):
    payload = base64.b64encode((BASE / 'tickets.csv').read_bytes()).decode()
    columns = [dict(name=c,sourceColumn=c,dataType='int64' if c in
                    ['TicketID','Hours','TargetHours','Reopened'] else 'string',summarizeBy='none')
               for c in headers]
    measures = {
        'Tickets':'COUNTROWS(Tickets)',
        'Resolved':'CALCULATE([Tickets], KEEPFILTERS(Tickets[Status] = "Resolved")) + 0',
        'Open tickets':'[Tickets] - [Resolved]',
        'Within target':'COUNTROWS(FILTER(Tickets, Tickets[Status] = "Resolved" && NOT ISBLANK(Tickets[Hours]) && Tickets[Hours] <= Tickets[TargetHours])) + 0',
        'SLA compliance':'DIVIDE([Within target], [Resolved])',
        'Reopen rate':'DIVIDE(SUM(Tickets[Reopened]), [Resolved])',
        'Average hours':'AVERAGE(Tickets[Hours])'
    }
    m = ['let',f'  Source = Csv.Document(Binary.FromText("{payload}", BinaryEncoding.Base64), [Delimiter=",", Encoding=65001]),',
         '  Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
         '  Nulls = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, {"Hours"}),',
         '  Typed = Table.TransformColumnTypes(Nulls, {{"TicketID", Int64.Type}, {"Hours", Int64.Type}, {"TargetHours", Int64.Type}, {"Reopened", Int64.Type}})',
         'in','  Typed']
    table = dict(name='Tickets',columns=columns,partitions=[dict(name='Tickets',mode='import',
                 source=dict(type='m',expression=m))],measures=[
        dict(name=k,expression=v,formatString='0.0%' if 'rate' in k or 'SLA' in k else
             ('0.0' if k=='Average hours' else '#,0')) for k,v in measures.items()])
    write(MODEL+'/model.bim',dict(name='ServiceDesk',compatibilityLevel=1601,
          model=dict(culture='en-US',tables=[table],defaultPowerBIDataSourceVersion='powerBI_V3')))
    write(MODEL+'/definition.pbism',{'$schema':SCHEMA+'semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0','settings':{}})


def report():
    write('ServiceDesk.pbip',{'$schema':SCHEMA.replace('item/','pbip/')+'pbipProperties/1.0.0/schema.json','version':'1.0',
          'artifacts':[{'report':{'path':REPORT}}],'settings':{'enableAutoRecovery':True}})
    write(REPORT+'/definition.pbir',{'$schema':SCHEMA+'report/definitionProperties/2.0.0/schema.json',
        'version':'4.0','datasetReference':{'byPath':{'path':'../'+MODEL}}})
    root=REPORT+'/definition/'
    write(root+'report.json',{'$schema':DEF+'report/2.0.0/schema.json','themeCollection':{}})
    write(root+'version.json',{'$schema':DEF+'versionMetadata/1.0.0/schema.json','version':'2.0.0'})
    page='b23a8e7b92ce05ac4381'
    write(root+'pages/pages.json',{'$schema':DEF+'pagesMetadata/1.0.0/schema.json','pageOrder':[page],'activePageName':page})
    folder=root+'pages/'+page+'/'
    write(folder+'page.json',{'$schema':DEF+'page/2.0.0/schema.json','name':page,
          'displayName':'Service desk | Jan–Jun 2026 · Synthetic','width':1280,'height':720,'displayOption':'FitToPage'})
    def projection(kind, field):
        return {'field':{kind:{'Expression':{'SourceRef':{'Entity':'Tickets'}},'Property':field}},
                'queryRef':'Tickets.'+field}
    def visual(i,kind,x,y,w,h,fields):
        name=f'{i:020x}'
        write(folder+'visuals/'+name+'/visual.json',{'$schema':DEF+'visualContainer/2.1.0/schema.json',
              'name':name,'position':dict(x=x,y=y,width=w,height=h,z=i,tabOrder=i),
              'visual':dict(visualType=kind,query={'queryState':{
              role:{'projections':[projection(*field)]} for role,field in fields.items()}})})
    for i,k in enumerate(['Tickets','Open tickets','SLA compliance','Reopen rate']):
        visual(i+1,'card',16+316*i,12,300,122,{'Values':('Measure',k)})
    for i,(kind,dim,k) in enumerate([('clusteredBarChart','Queue','SLA compliance'),
            ('lineChart','OpenedMonth','Tickets'),('clusteredColumnChart','Priority','Average hours'),
            ('clusteredBarChart','Queue','Open tickets')]):
        visual(i+5,kind,16+632*(i%2),150+285*(i//2),616,265,{'Category':('Column',dim),'Y':('Measure',k)})


if __name__=='__main__':
    model(generate())
    report()
