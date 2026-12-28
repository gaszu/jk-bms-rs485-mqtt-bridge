"""Independent factual transcription of manufacturer Modbus tables; no transport code."""
import csv,json,copy
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).parent
rows=[]
scales={'mV':(.001,'V'),'mA':(.001,'A'),'mW':(.001,'W'),'mAh':(.001,'Ah'),'µΩ':(.001,'mΩ'),'mΩ':(1,'mΩ'),'0.1°C':(.1,'°C'),'°C':(1,'°C'),'s':(1,'s'),'µs':(1,'µs'),'h':(1,'h'),'0.1h':(.1,'h'),'0.1s':(.1,'s'),'0.01V':(.01,'V'),'%':(1,'%'),'count':(1,'count')}
on={'0':'off','1':'on'}
fault={'0':'normal','1':'fault'}
present={'0':'absent','1':'present'}
def add(b,o,l,t,a,n,p,u='',v=None,note='',bit=None,byte=None,cell=None):
    f,unit=scales.get(u,(None,None))
    d=dict(profile='V1.1',base=f'0x{b:04X}',offset=f'0x{o:04X}',address=f'0x{b+o:04X}',parent_register_bytes=l,declared_type=t,field_bytes=(1 if byte is not None else l),access=a,field=n,pdf_page=p,raw_unit=u or None,scale=f,unit=unit,values=v,bit=bit,byte_index=byte,cell_index=cell,byte_order=('not specified' if t=='FLOAT' else 'ASCII sequence' if t=='ASCII' else 'table order; unverified' if byte is not None else 'bit index' if bit is not None else 'big-endian (protocol examples)' if l>1 else 'single byte'),compatibility_HW15_FW15_41='unverified',compatibility_HW19='unverified',model_16S=('not physical cell on 16S' if cell is not None and cell>=16 else 'conditional on target firmware'),passive_DATA_SETUP='unverified; no primary byte map',readable=a!='W',write_enabled=False,note=note)
    rows.append(d)
def field(o,l,t,a,n,p,u='',v=None,note='',**kw): add(0x1000,o,l,t,a,n,p,u,v,note,**kw)
names='VolSmartSleep VolCellUV VolCellUVPR VolCellOV VolCellOVPR VolBalanTrig VolSOC100% VolSOC0% VolCellRCV VolCellRFV VolSysPwrOff CurBatCOC TIMBatCOCPDly TIMBatCOCPRDly CurBatDcOC TIMBatDcOCPDly TIMBatDcOCPRDly TIMBatSCPRDly CurBalanMax TMPBatCOT TMPBatCOTPR TMPBatDcOT TMPBatDcOTPR TMPBatCUT TMPBatCUTPR TMPMosOT TMPMosOTPR CellCount BatChargeEN BatDisChargeEN BalanEN'.split()
units=['mV']*11+['mA','s','s','mA','s','s','s','mA']+['0.1°C']*8+['count']+['']*3
for i,(n,u) in enumerate(zip(names,units)): field(i*4,4,'INT32' if 19<=i<=26 else 'UINT32','RW',n,6,u,on if i>=28 else None)
for o,n,u in [(0x7c,'CapBatCell','mAh'),(0x80,'SCPDelay','µs'),(0x84,'VolStartBalan','mV')]:field(o,4,'UINT32','RW',n,7,u)
for i in range(32):field(0x88+4*i,4,'UINT32','RW',f'CellConWireRes{i}',7,'µΩ',cell=i)
field(0x108,4,'UINT32','RW','DevAddr',8,'H',note='H printed; meaning not defined in map.')
field(0x10c,4,'UINT32','RW','TIMProdischarge',8,'s')
for i,n in enumerate(['HeatEN','Disable temp-sensor','GPS Heartbeat','Port Switch','LCD Always On','Special Charger','SmartSleep','DisablePCLModule','TimedStoredData','ChargingFloatMode']):field(0x114,2,'UINT16','RW',n,8,v={'0':'CAN','1':'RS485'} if i==3 else on,bit=i)
field(0x118,2,'UINT8','RW','TIMSmartSleep',8,'h',byte=0)
field(0x118,2,'UINT8','R','Data-field enable control 0',8,byte=1)
def rt(o,l,t,n,p,u='',v=None,note='',**kw):add(0x1200,o,l,t,'R',n,p,u,v,note,**kw)
for i in range(32):rt(i*2,2,'UINT16',f'CellVol{i}',8 if i<=20 else 9,'mV',cell=i)
for i in range(32):rt(0x40,4,'UINT32',f'CellSta bit {i}',9,v=present,bit=i,cell=i)
rt(0x44,2,'UINT16','CellVolAve',9,'mV')
rt(0x46,2,'UINT16','CellVdifMax',9,'mV')
rt(0x48,2,'UINT8','MaxVolCellNbr',9,byte=0,note='Index base unspecified.')
rt(0x48,2,'UINT8','MinVolCellNbr',9,byte=1,note='Index base unspecified.')
for i in range(32):rt(0x4a+2*i,2,'UINT16',f'CellWireRes{i}',9 if i<=18 else 10,'mΩ',cell=i)
rt(0x8a,2,'INT16','TempMos',10,'0.1°C')
for i in range(32):rt(0x8c,4,'UINT32',f'CellWireResSta bit {i}',10,v=fault,bit=i,cell=i)
for o,l,t,n,u in [(0x90,4,'UINT32','BatVol','mV'),(0x94,4,'UINT32','BatWatt','mW'),(0x98,4,'INT32','BatCurrent','mA'),(0x9c,2,'INT16','TempBat1','0.1°C'),(0x9e,2,'INT16','TempBat2','0.1°C')]:rt(o,l,t,n,10,u)
alarms=['AlarmWireRes','AlarmMosOTP','AlarmCellQuantity','AlarmCurSensorErr','AlarmCellOVP','AlarmBatOVP','AlarmChOCP','AlarmChSCP','AlarmChOTP','AlarmChUTP','AlarmCPUAuxCommuErr','AlarmCellUVP','AlarmBatUVP','AlarmDchOCP','AlarmDchSCP','AlarmDchOTP','AlarmChargeMOS','AlarmDischargeMOS','GPSDisconneted','Modify PWD. in time','Discharge On Failed','Battery Over Temp Alarm']
for i,n in enumerate(alarms):rt(0xa0,4,'UINT32',n,10 if i<=14 else 11,v=fault,bit=i)
for n in ['Temperature sensor anomaly','PLCModule anomaly']:rt(0xa0,4,'UINT32',n,11,note='Listed without bit index; deliberately unmapped.')
rt(0xa4,2,'INT16','BalanCurrent',11,'mA')
rt(0xa6,2,'UINT8','BalanSta',11,v={'0':'off','1':'charge','2':'discharge'},byte=0,note='Percent printed on this row in V1.1, contrary to enum; not used.')
rt(0xa6,2,'UINT8','SOCStateOfcharge',11,'%',byte=1,note='Percent confirmed V1.0; misplaced in V1.1.')
for o,l,t,n,u in [(0xa8,4,'INT32','SOCCapRemain','mAh'),(0xac,4,'UINT32','SOCFullChargeCap','mAh'),(0xb0,4,'UINT32','SOCCycleCount','count'),(0xb4,4,'UINT32','SOCCycleCap','mAh'),(0xba,2,'UINT16','UserAlarm',''),(0xbc,4,'UINT32','RunTime','s'),(0xc2,2,'UINT16','UserAlarm2','')]:rt(o,l,t,n,11,u)
rt(0xb8,2,'UINT8','SOCSOH',11,'%',byte=0)
rt(0xb8,2,'UINT8','Precharge',11,v=on,byte=1)
for i,n in enumerate(['Charge','Discharge']):rt(0xc0,2,'UINT8',n,11,v=on,byte=i)
for i,n in enumerate('TimeDcOCPR TimeDcSCPR TimeCOCPR TimeCSCPR TimeUVPR TimeOVPR'.split()):rt(0xc4+2*i,2,'UINT16',n,11,'s')
for i in range(6):rt(0xd0,2,'UINT8','MOS TempSensorAbsent' if i==0 else f'BATTempSensor{i}Absent',11,v=present,byte=0,bit=i,note='Polarity 1=normal 0=absent despite name; MOS row lacks separate legend.')
rt(0xd0,2,'UINT8','Heating',12,v=on,byte=1)
for o,l,t,n,u in [(0xd2,2,'UINT16','Reserved',''),(0xd4,2,'UINT16','TimeEmergency','s'),(0xd6,2,'UINT16','BatDisCurCorrect',''),(0xd8,2,'UINT16','VolChargCur','mV'),(0xda,2,'UINT16','VolDischargCur','mV'),(0xdc,4,'FLOAT','BatVolCorrect',''),(0xe4,2,'UINT16','BatVol','0.01V'),(0xe6,2,'INT16','HeatCurrent','mA'),(0xf0,4,'UINT32','SysRunTicks','0.1s'),(0xf8,2,'INT16','TempBat3','0.1°C'),(0xfa,2,'INT16','TempBat4','0.1°C'),(0xfc,2,'INT16','TempBat5','0.1°C'),(0x100,4,'UINT32','RTCTicks',''),(0x108,4,'UINT32','TimeEnterSleep','s')]:rt(o,l,t,n,12,u,note='Epoch 2020-01-01; tick unit unspecified.' if o==0x100 else '')
for o,n,m in [(0xee,'RVD','ChargerPlugged'),(0x10c,'PCLModuleSta','RVD')]:
    rt(o,2,'UINT8',n,12,v=on if o==0x10c else None,byte=0)
    rt(o,2,'UINT8',m,12,v={'0':'unplugged','1':'plugged'} if o==0xee else None,byte=1)
def stat(o,l,t,a,n,p,u='',**kw):add(0x1400,o,l,t,a,n,p,u,**kw)
for o,l,t,n,u in [(0,16,'ASCII','ManufacturerDeviceID',''),(0x10,8,'ASCII','HardwareVersion',''),(0x18,8,'ASCII','SoftwareVersion',''),(0x20,4,'UINT32','ODDRunTime','s'),(0x24,4,'UINT32','PWROnTimes','count')]:stat(o,l,t,'R',n,12,u)
for o,n,m,a,c in [(0xb2,'UART1MPRTOLNbr','CANMPRTOLNbr','RW','RW'),(0xd4,'UART2MPRTOLNbr','UART2MPRTOLEnable[0]','RW','R'),(0xe4,'LCDBuzzerTrigger','DRY1Trigger','RW','RW'),(0xe6,'DRY2Trigger','UARTMPTLVer','RW','R'),(0x104,'RCVTime','RFVTime','RW','RW'),(0x106,'CANMPTLVer','RVD','R','R')]:
    for i,(name,access) in enumerate([(n,a),(m,c)]):stat(o,2,'UINT8',access,name,12 if o<0x100 else 13,'0.1h' if o==0x104 else '',byte=i)
for o,n in [(0xb4,'UART1MPRTOLEnable'),(0xc4,'UARTMPRTOLEnable[0-15]')]:stat(o,16,'UINT8','R',n,12,note='16-byte array; individual meanings unspecified.')
for i,n in enumerate('LCDBuzzerTriggerVal LCDBuzzerReleaseVal DRY1TriggerVal DRY1ReleaseVal DRY2TriggerVal DRY2ReleaseVal DataStoredPeriod'.split()):stat(0xe8+4*i,4,'INT32','RW',n,12 if i==0 else 13)
for o,l,t,n,u in [(0,4,'UINT16','VoltageCalibration','mV'),(4,2,'UINT16','Shutdown',''),(6,4,'UINT16','CurrentCalibration','mA'),(0xa,2,'UINT16','LI-ION',''),(0xc,2,'UINT16','LIFEPO4',''),(0xe,2,'UINT16','LTO',''),(0x10,2,'UINT16','Emergency',''),(0x12,4,'UINT32','Timecalibration','')]:add(0x1600,o,l,t,'W',n,13,u,note='Write-only action, intentionally disabled.'+(' Declared type conflicts with length.' if l==4 and t=='UINT16' else ''))
# V1.0 separately source-checked, retaining errors as documented.
for r in copy.deepcopy(rows):
    b,o=int(r['base'],16),int(r['offset'],16)
    n=r['field']; bit=r['bit']; cell=r['cell_index']
    if (b==0x1000 and o in (0x20,0x24)) or (b==0x1000 and o==0x114 and bit>=7) or (b==0x1200 and (n in ['Temperature sensor anomaly','PLCModule anomaly','BATTempSensor3Absent'])) or (b==0x1400 and o>=0xb2): continue
    r['profile']='V1.0'
    if b==0x1000:
        r['pdf_page']=4 if o<=0x80 else 5 if o<=0x10c else 6
        if n.startswith('CellConWireRes') and cell>0:
            r['declared_type']=f'UINT{32+cell}';r['note']='V1.0 printed type inconsistent with 4-byte length; V1.1 corrected to UINT32.'
    elif b==0x1200:
        r['pdf_page']=6 if o<=0x2e else 7 if o<=0x74 else 8 if o<=0x9e or (o==0xa0 and bit<=17) else 9 if o<=0xda else 10
        if n=='Heating': r['pdf_page']=9
        if n=='BalanSta' or n=='SOCStateOfcharge':r['note']=''
        if n=='BatDisCurCorrect':r['field']='BatCurCorrect'
        if n=='HeatCurrent':r['declared_type']='UINT16'
    else:r['pdf_page']=10
    rows.append(r)
start=len(rows)
for i,n in enumerate(['TMPBatOTA','TMPBatOTAR']):field(0x116,2,'INT8','RW',n,6,'°C',byte=i)
for o,n in [(0xe0,'ChargePWMDutyCyle'),(0xe2,'DischargePWMDutyCyle')]:rt(o,2,'UINT16',n,10,'%')
rt(0xf4,4,'UINT32','PVDTrigTimestamps',10,'0.1s')
for r in rows[start:]:r['profile']='V1.0'
rows.sort(key=lambda r:(r['profile'],r['base'],r['offset'],r['byte_index'] if r['byte_index'] is not None else -1,r['bit'] if r['bit'] is not None else -1,r['field']))
sources={
'V1.0':{'title':'JK BMS RS485 Modbus Generic Protocol V1.0','url':'https://cdn.shopify.com/s/files/1/0709/3338/1309/files/RS485_Modbus_V1.0.pdf?v=1780727237','sha256':'6caa200a925cdb67d01c816112052775ec7b41c35c98582c048ea0e1eba030dd','pages':10},
'V1.1':{'title':'JK BMS RS485 Modbus Generic Protocol V1.1','url':'https://cdn.shopify.com/s/files/1/0709/3338/1309/files/BMS_RS485_Modbus_V1.1_7dda8b75-5c6e-4ddb-99ff-fb4b4cd1e1cc.pdf?v=1784955711','sha256':'b9b3f1e417017cff32ec112b6238663204133bb551a1a4a88c9d139c16d22739','pages':15}}
for r in rows:
    r['source_url']=sources[r['profile']]['url']
    r['documented_range']=None
    if r['field']=='CellCount': r['note'] += ' PB hardware family specifies 8–16 cells (not documented as register range).'
result={'schema':'jk-modbus-catalog-1','sources':sources,'notes':['Generic register maps, not verified on target firmware.','No live connection or commands; all writes disabled.','Address is printed byte-indexed base+offset; packed fields are not independent Modbus addresses.','Scale is multiplier to normalized unit; null means unspecified.','Generic 32-cell slots do not imply physical 32 cells on PB16S.'], 'fields':rows}
(ROOT/'catalog.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
with (ROOT/'catalog.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
    for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,dict) else v for k,v in r.items()})
print(Counter(r['profile'] for r in rows), Counter((r['profile'],r['access']) for r in rows))
