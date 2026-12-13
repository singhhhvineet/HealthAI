from flask import Flask, render_template, request, redirect, url_for, flash, send_file, abort
import sqlite3, os, io
from datetime import datetime, date
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm

BASE=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(BASE,'healthai.sqlite3')
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','change-this-before-deployment')

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS patients(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, name TEXT NOT NULL, age INTEGER NOT NULL, sex TEXT, email TEXT, phone TEXT, notes TEXT, created TEXT NOT NULL)''')
        c.execute('''CREATE TABLE IF NOT EXISTS readings(id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id INTEGER NOT NULL, recorded TEXT NOT NULL, height REAL NOT NULL, weight REAL NOT NULL, systolic INTEGER, diastolic INTEGER, glucose REAL, sleep REAL, activity REAL, mood TEXT, notes TEXT, bmi REAL NOT NULL, FOREIGN KEY(patient_id) REFERENCES patients(id))''')

def metrics(row):
    bmi=float(row['weight'])/(float(row['height'])/100)**2
    if row['age']<18: cat='Adult BMI categories not applicable'
    elif bmi<18.5: cat='Below adult reference range'
    elif bmi<25: cat='Within adult reference range'
    elif bmi<30: cat='Above adult reference range'
    else: cat='High adult BMI range'
    return round(bmi,1),cat

def wellness_report(person, rows):
    """Conservative, rule-based wellness summary; not a diagnosis."""
    if not rows:
        return {'headline':'Not enough information yet', 'summary':'Add a measurement to create a personal wellness summary.', 'focus':['Record height and weight, then add any available blood pressure, glucose and sleep measurements.'], 'doctor':False, 'doctor_text':'No assessment is possible until measurements are recorded.'}
    r=rows[0]
    bmi, category=metrics({'weight':r['weight'],'height':r['height'],'age':person['age']})
    points=[]; focus=[]; doctor=False; urgent=False
    if person['age'] < 18:
        points.append('Adult BMI categories are not used for this age group; a paediatric growth assessment is needed for interpretation.')
        focus.append('Discuss growth, nutrition and activity with a qualified paediatric healthcare professional rather than using adult BMI cut-offs.')
    elif bmi < 18.5:
        points.append(f'BMI is {bmi}, below the usual adult reference range. BMI alone cannot explain the reason.')
        focus.append('Focus on regular balanced meals and adequate nutrition. Arrange a clinician or dietitian review, especially if weight loss is unintentional.')
    elif bmi >= 25:
        points.append(f'BMI is {bmi}, above the usual adult reference range. BMI is a screening measure and does not assess body composition.')
        focus.append('Prioritise sustainable habits: balanced meals, regular movement, strength-building activity and consistent sleep. Avoid crash diets.')
    else:
        points.append(f'BMI is {bmi}, within the usual adult reference range. This does not by itself confirm overall health.')
        focus.append('Maintain balanced nutrition, regular activity, sleep and routine preventive healthcare.')
    if r['systolic'] is not None and r['diastolic'] is not None:
        sysv,diav=int(r['systolic']),int(r['diastolic'])
        if sysv >= 180 or diav >= 120:
            urgent=True; doctor=True
            points.append(f'Recorded blood pressure is {sysv}/{diav} mmHg, a very high reading that needs prompt attention.')
            focus.append('Sit quietly and repeat the measurement after at least one minute. If it remains this high, seek urgent medical care; with chest pain, breathlessness, weakness, vision change or difficulty speaking, seek emergency help immediately.')
        elif sysv >= 140 or diav >= 90:
            doctor=True
            points.append(f'Recorded blood pressure is {sysv}/{diav} mmHg. A single reading cannot diagnose hypertension, but this is high enough to recheck and discuss if repeated.')
            focus.append('Repeat blood pressure correctly on separate occasions and arrange a healthcare professional review if readings remain elevated.')
        else:
            points.append(f'Recorded blood pressure is {sysv}/{diav} mmHg. A single reading is only a snapshot.')
    if r['sleep'] is not None:
        if person['age'] >= 18 and float(r['sleep']) < 7:
            points.append(f'Sleep was recorded as {r["sleep"]} hours, below the commonly recommended 7 or more hours for most adults.')
            focus.append('Try a consistent sleep and wake time, reduce late caffeine and create a quiet wind-down routine.')
        elif float(r['sleep']) > 12:
            points.append(f'Sleep was recorded as {r["sleep"]} hours. Persistent unusually long sleep or ongoing tiredness is worth discussing with a clinician.')
    if r['glucose'] is not None:
        points.append('Glucose was recorded, but interpretation depends on whether the sample was fasting, random or taken after a meal; this record does not classify it.')
        focus.append('Record whether glucose was fasting or post-meal and review unexpected or repeatedly abnormal results with a healthcare professional.')
    if r['notes']:
        points.append('Additional context is present in the measurement notes; review it alongside the values.')
    headline='Needs timely clinical review' if urgent else ('Consider a healthcare review' if doctor else 'Wellness overview')
    summary=' '.join(points)
    doctor_text=('This record contains a finding that warrants prompt medical attention.' if urgent else ('Some recorded values merit rechecking and discussion with a qualified healthcare professional.' if doctor else 'No urgent concern can be established from this limited record. This is not a medical clearance or diagnosis.'))
    return {'headline':headline,'summary':summary,'focus':focus,'doctor':doctor,'urgent':urgent,'doctor_text':doctor_text}

@app.context_processor
def inject(): return {'today':date.today().isoformat(), 'now_local':datetime.now().strftime('%Y-%m-%dT%H:%M')}

@app.template_filter('display_datetime')
def display_datetime(value):
    try:
        parsed=datetime.fromisoformat(value)
        return parsed.strftime('%d %b %Y · %I:%M %p') if ('T' in value or ' ' in value) else parsed.strftime('%d %b %Y')
    except (TypeError, ValueError): return value

@app.route('/')
def dashboard():
    with db() as c:
        total=c.execute('select count(*) n from patients').fetchone()['n']
        readings=c.execute('select count(*) n from readings').fetchone()['n']
        latest=c.execute('''select r.*,p.name,p.code,p.id pid from readings r join patients p on p.id=r.patient_id order by r.recorded desc,r.id desc limit 7''').fetchall()
        patients=c.execute('select * from patients order by created desc limit 5').fetchall()
        month=c.execute("select count(*) n from readings where recorded >= date('now','-30 day')").fetchone()['n']
    return render_template('dashboard.html',total=total,readings=readings,month=month,latest=latest,patients=patients)

@app.route('/patients')
def patients():
    q=request.args.get('q','').strip()
    with db() as c:
        rows=c.execute('select p.*,count(r.id) visits from patients p left join readings r on r.patient_id=p.id where p.name like ? or p.code like ? group by p.id order by p.name',(f'%{q}%',f'%{q}%')).fetchall()
    return render_template('patients.html',patients=rows,q=q)

@app.route('/patients/new',methods=['GET','POST'])
def new_patient():
    if request.method=='POST':
        name=request.form.get('name','').strip(); age=request.form.get('age','').strip()
        if not name or not age.isdigit() or not 1<=int(age)<=120:
            flash('Enter a name and a valid age between 1 and 120.','error'); return render_template('patient_form.html')
        with db() as c:
            code='HA-'+datetime.now().strftime('%y%m%d')+'-'+str(int(datetime.now().timestamp()))[-5:]
            c.execute('insert into patients(code,name,age,sex,email,phone,notes,created) values(?,?,?,?,?,?,?,?)',(code,name,int(age),request.form.get('sex',''),request.form.get('email','').strip(),request.form.get('phone','').strip(),request.form.get('notes','').strip(),date.today().isoformat()))
            pid=c.execute('select last_insert_rowid()').fetchone()[0]
        flash('Patient profile created. Add a first reading to begin the timeline.','success'); return redirect(url_for('patient_detail',pid=pid))
    return render_template('patient_form.html')

@app.route('/patients/<int:pid>')
def patient_detail(pid):
    with db() as c:
        p=c.execute('select * from patients where id=?',(pid,)).fetchone()
        if not p: abort(404)
        rows=c.execute('select * from readings where patient_id=? order by recorded desc,id desc',(pid,)).fetchall()
    history=[]
    for r in rows:
        bmi,cat=metrics({'weight':r['weight'],'height':r['height'],'age':p['age']})
        history.append(dict(r)|{'bmi':bmi,'category':cat})
    return render_template('patient_detail.html',p=p,readings=history,report=wellness_report(p,rows))

@app.route('/patients/<int:pid>/reading',methods=['GET','POST'])
def new_reading(pid):
    with db() as c: p=c.execute('select * from patients where id=?',(pid,)).fetchone()
    if not p: abort(404)
    if request.method=='POST':
        try:
            h=float(request.form['height']); w=float(request.form['weight']); syst=request.form.get('systolic') or None; dias=request.form.get('diastolic') or None; glu=request.form.get('glucose') or None; sleep=request.form.get('sleep') or None; activity=request.form.get('activity') or None
            if not 50<=h<=250 or not 2<=w<=500: raise ValueError('Height must be 50–250 cm and weight 2–500 kg.')
            if syst and not 30<=int(syst)<=300: raise ValueError('Check systolic blood pressure.')
            if dias and not 20<=int(dias)<=200: raise ValueError('Check diastolic blood pressure.')
            if glu and not 1<=float(glu)<=1000: raise ValueError('Check glucose value.')
            if sleep and not 0<=float(sleep)<=24: raise ValueError('Sleep must be between 0 and 24 hours.')
            if activity and not 0<=float(activity)<=24: raise ValueError('Daily activity must be between 0 and 24 hours.')
            bmi=w/(h/100)**2
            recorded_raw=request.form.get('recorded') or datetime.now().strftime('%Y-%m-%dT%H:%M')
            try:
                recorded_dt=datetime.strptime(recorded_raw, '%Y-%m-%dT%H:%M')
            except ValueError:
                raise ValueError('Enter a valid date and time for this measurement.')
            recorded=recorded_dt.strftime('%Y-%m-%d %H:%M:%S')
            with db() as c: c.execute('''insert into readings(patient_id,recorded,height,weight,systolic,diastolic,glucose,sleep,activity,mood,notes,bmi) values(?,?,?,?,?,?,?,?,?,?,?,?)''',(pid,recorded,h,w,syst,dias,glu,sleep,activity,request.form.get('mood',''),request.form.get('notes','').strip(),bmi))
            flash('Reading saved to the patient timeline.','success'); return redirect(url_for('patient_detail',pid=pid))
        except (ValueError,KeyError) as e: flash(str(e) or 'Check the entered values.','error')
    return render_template('reading_form.html',p=p)


@app.route('/patients/<int:pid>/delete',methods=['POST'])
def delete_patient(pid):
    with db() as c:
        patient=c.execute('select id,name from patients where id=?',(pid,)).fetchone()
        if not patient:
            abort(404)
        # Remove dependent measurements first, then the patient profile.
        c.execute('delete from readings where patient_id=?',(pid,))
        c.execute('delete from patients where id=?',(pid,))
    flash(f"Patient profile for {patient['name']} and its measurement history were deleted.",'success')
    return redirect(url_for('patients'))

@app.route('/patients/<int:pid>/report.pdf')
def patient_pdf(pid):
    with db() as c:
        p=c.execute('select * from patients where id=?',(pid,)).fetchone(); rows=c.execute('select * from readings where patient_id=? order by recorded desc,id desc',(pid,)).fetchall()
    if not p: abort(404)
    buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=17*mm)
    st=getSampleStyleSheet(); st.add(ParagraphStyle(name='SmallMuted',parent=st['BodyText'],fontSize=8,textColor=colors.HexColor('#667085'),leading=11))
    report=wellness_report(p,rows)
    story=[Paragraph('HEALTHAI  /  PERSONAL HEALTH RECORD',st['Heading3']),Spacer(1,5*mm),Paragraph(p['name'],st['Title']),Paragraph(f"Record {p['code']}  ·  Age {p['age']}  ·  Generated {datetime.now().strftime('%d %b %Y, %H:%M')}",st['SmallMuted']),Spacer(1,6*mm),Paragraph('Wellness summary',st['Heading2']),Paragraph(report['headline'],st['Heading3']),Paragraph(report['summary'],st['BodyText']),Spacer(1,3*mm),Paragraph('<b>Suggested areas to focus on</b>',st['BodyText'])]
    for item in report['focus']: story += [Paragraph('• '+item,st['BodyText']),Spacer(1,1.5*mm)]
    story += [Paragraph(report['doctor_text'],st['BodyText']),Spacer(1,7*mm),Paragraph('Measurement history',st['Heading2'])]
    data=[['Date & time','Height','Weight','BMI','BP','Glucose','Sleep']]
    for r in rows:
        bmi=round(r['weight']/(r['height']/100)**2,1); bp=(str(r['systolic'])+'/'+str(r['diastolic'])) if r['systolic'] and r['diastolic'] else '—'
        data.append([datetime.fromisoformat(r['recorded']).strftime('%d %b %Y, %H:%M') if 'T' in r['recorded'] or ' ' in r['recorded'] else r['recorded'],f"{r['height']:g} cm",f"{r['weight']:g} kg",str(bmi),bp,str(r['glucose'] or '—'),str(r['sleep'] or '—')])
    if len(data)==1: data.append(['No readings recorded','','','','','',''])
    t=Table(data,repeatRows=1,colWidths=[25*mm,23*mm,22*mm,17*mm,20*mm,22*mm,18*mm]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eef3f8')),('TEXTCOLOR',(0,0),(-1,0),colors.HexColor('#344054')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#dce3eb')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#fafbfd')]),('PADDING',(0,0),(-1,-1),7)])); story += [t,Spacer(1,8*mm),Paragraph('Interpretation and use',st['Heading2']),Paragraph('This document is a record of values entered into HealthAI. The wellness summary is a cautious, rule-based guide based only on the latest recorded values; it is not a diagnosis. Seek professional care for persistent concerns and urgent care for severe symptoms. BMI is calculated from recorded height and weight; adult BMI reference categories are not intended for children and adolescents. This software is an educational wellness-record application, not a medical device. It does not diagnose, predict disease, or replace assessment by a qualified healthcare professional. Verify measurements and discuss health concerns with a clinician.',st['BodyText'])]
    doc.build(story); buf.seek(0); return send_file(buf,as_attachment=True,download_name=f"HealthAI_{p['code']}_report.pdf",mimetype='application/pdf')

@app.route('/analytics')
def analytics():
    with db() as c:
        rows=c.execute('select recorded,bmi,weight,systolic,glucose from readings order by recorded').fetchall()
        counts=c.execute('''select count(*) total, sum(case when bmi<18.5 then 1 else 0 end) low, sum(case when bmi>=25 then 1 else 0 end) high from readings''').fetchone()
    series=[{'date':r['recorded'],'bmi':round(r['bmi'],1),'weight':r['weight']} for r in rows]
    return render_template('analytics.html',series=series,counts=counts)

@app.route('/about')
def about(): return render_template('about.html')

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5001)))
