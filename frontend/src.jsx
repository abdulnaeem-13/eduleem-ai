import React,{useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

const glyphs={
 logo:'M3 8 12 3l9 5-9 5-9-5Zm0 4 9 5 9-5M3 16l9 5 9-5', overview:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 sparkle:'M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2ZM20 2v4m-2-2h4', quiz:'M8 4H5v17h14V4h-3M8 3h8v4H8zM8 12h8M8 16h6',
 bars:'M3 20h18M6 16v-5m6 5V4m6 12V8', career:'M3 7h18v13H3zM8 7V4h8v3M3 12c6 4 12 4 18 0m-9 0v4',
 user:'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21a8 8 0 0 1 16 0', logout:'M10 3H4v18h6m4-5 4-4-4-4M8 12h13',
 arrow:'M4 12h15m-6-6 6 6-6 6', up:'M7 17 17 7M7 7h10v10', book:'M2 5c4-1 7 0 10 2 3-2 6-3 10-2v14c-4-1-7 0-10 2-3-2-6-3-10-2zM12 7v14',
 target:'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Zm0-5a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z',
 clock:'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Zm0-15v6l4 2', people:'M9 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 0 1 14 0m1-16a4 4 0 0 1 0 7m1 3a6 6 0 0 1 4 6',
 upload:'M12 16V3m-5 5 5-5 5 5M4 16v5h16v-5', menu:'M3 6h18M3 12h18M3 18h18', check:'m4 12 5 5L20 6', send:'m3 3 18 9-18 9 3-9-3-9Zm3 9h15'
};
const I=({n,size=20})=><svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={glyphs[n]}/></svg>;
const brand=<div className="brand"><span className="mark"><I n="logo" size={22}/></span><span>Eduleem<span className="brand-ai"> AI</span><small>LEARNING WORKSPACE</small></span></div>;
const studentNav=[['overview','Overview','overview'],['tutor','AI Tutor','sparkle'],['assess','Assessments','quiz'],['skills','Skill Gaps','bars'],['career','Career Practice','career']];
const trainerNav=[['trainer','Trainer Overview','people'],['library','Course Library','book']];
const levels=['Beginner','Intermediate','Advanced'];
const initialCourses=['Google Cloud Administrator','AWS Solutions Architect','DevOps','Google Cloud','Artificial Intelligence','Data Science','Cybersecurity'];
const dateLabel=new Intl.DateTimeFormat('en-IN',{month:'short',day:'numeric',timeZone:'Asia/Kolkata'});
async function api(path,method='GET',body){
 const r=await fetch('/api'+path,{method,headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});
 const result=await r.json().catch(()=>({}));
 if(!r.ok)throw new Error(typeof result.detail==='string'?result.detail:r.status===413?'The selected file is too large.':'Could not complete the request. Check your connection and inputs.');
 return result;
}
const ErrorBox=({error})=>error?<div className="error" role="alert">{error}</div>:null;
function useAction(){
 const [busy,B]=useState(false),[error,E]=useState('');
 const run=async f=>{B(true);E('');try{await f()}catch(e){E(e.message)}finally{B(false)}};
 return {busy,error,run,E};
}
function Button({children,icon='arrow',variant='',...rest}){return <button className={'btn '+variant} {...rest}>{children}{icon&&<I n={icon} size={17}/>}</button>}
function Select({label,value,onChange,options}){return <label>{label}<select value={value} onChange={e=>onChange(e.target.value)}>{options.map(o=>Array.isArray(o)?<option key={o[0]} value={o[0]}>{o[1]}</option>:<option key={o}>{o}</option>)}</select></label>}
function PasswordField({register}) {
 const [visible,setVisible]=useState(false);
 const id=register?'registration-password':'login-password';
 return <div className="password-field">
  <label htmlFor={id}>Password</label>
  <div className="password-control">
   <input id={id} name="password" type={visible?'text':'password'} minLength={register?10:1} maxLength={128} required autoComplete={register?'new-password':'current-password'} placeholder={register?'At least 10 characters':'Enter your password'}/>
   <button type="button" className="password-toggle" aria-label={visible?'Hide password':'Show password'} aria-controls={id} aria-pressed={visible} onClick={()=>setVisible(current=>!current)}>{visible?'Hide':'Show'}</button>
  </div>
 </div>;
}
function Orbit(){
 return <svg className="orbit" viewBox="0 0 440 235" fill="none" aria-hidden="true">
 <defs><linearGradient id="h" x1="122" y1="34" x2="350" y2="214" gradientUnits="userSpaceOnUse"><stop stopColor="#ffebba"/><stop offset="1" stopColor="#d55225"/></linearGradient><linearGradient id="f" x1="106" y1="116" x2="352" y2="220" gradientUnits="userSpaceOnUse"><stop stopColor="#fce1a1" stopOpacity=".95"/><stop offset="1" stopColor="#e46735" stopOpacity=".4"/></linearGradient><pattern id="dots" width="17" height="17" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#8f421e" opacity=".24"/></pattern></defs>
 <path fill="url(#dots)" d="M27 9h399v222H27z"/>
 <ellipse cx="252" cy="126" rx="171" ry="65" transform="rotate(-19 252 126)" stroke="#a74c2b" strokeOpacity=".27"/>
 <ellipse cx="252" cy="126" rx="158" ry="54" transform="rotate(19 252 126)" stroke="#a74c2b" strokeOpacity=".24" strokeDasharray="4 6"/>
 <path d="m116 159 133-61 116 54-117 65-132-58Z" fill="url(#f)" stroke="#a6462c"/><path d="m116 143 133-61 116 54-117 65-132-58Z" fill="#fbca88" stroke="#a6462c"/><path d="M116 143v16l132 58v-16m117-65v16l-117 65" fill="#e68554" fillOpacity=".5" stroke="#a6462c"/>
 <path d="m134 117 116-54 106 50-106 57-116-53Z" fill="#f8e2b8" stroke="#a6462c"/><path d="M134 117v13l116 54 106-58v-13m-106 57v14" stroke="#a6462c"/>
 <path d="m155 91 95-47 89 43-89 49-95-45Z" fill="url(#h)" stroke="#9e422b"/><path d="M155 91v17l95 45 89-50V87m-89 49v17" stroke="#982e1a" fill="#dc7147" fillOpacity=".38"/>
 <path d="m204 88 46-22 44 21-44 24-46-23Z" stroke="#fff3d1" strokeWidth="1.4"/><path d="m226 89 24-12 22 11-22 11-24-10Z" fill="#fff1c7" opacity=".85"/>
 <circle cx="379" cy="77" r="6" fill="#c94c26"/><circle cx="103" cy="173" r="4" fill="#9c4828"/><circle cx="319" cy="203" r="4" fill="#eb8556"/>
 <path d="M119 64v22m-11-11h22M375 173v16m-8-8h16M324 32v20m-10-10h20" stroke="#a6462c"/><path d="M88 117h18m283 15h22M246 26v16" stroke="#a6462c" strokeOpacity=".4"/>
 </svg>
}
function Auth({cfg,onUser}){
 const [register,S]=useState(false),[course,C]=useState(cfg.courses[0]),[level,L]=useState(levels[0]);
 const {busy,error,run,E}=useAction();
 const submit=e=>{e.preventDefault();const vals=Object.fromEntries(new FormData(e.currentTarget));run(async()=>onUser(await api(register?'/register':'/login','POST',register?{...vals,course,level}:vals)))};
 const demo=role=>run(async()=>onUser(await api('/login','POST',{email:role+'@eduleem.test',password:role==='trainer'?'TrainerDemo2026!':'StudentDemo2026!'})));
 return <main className="auth"><section className="auth-art">{brand}<div><p className="eyebrow">THE LEARNING WORKSPACE</p><h1>Build skills.<br/>Go further<span>.</span></h1><p>Course-grounded answers, practice that adapts to you, and a clearer path to your next role.</p></div><Orbit/><small>EDULEEM TRAINING PROGRAMS</small></section><section className="auth-form"><div className="form-inner"><p className="eyebrow">YOUR NEXT STEP</p><h2>{register?'Create your account':'Welcome back'}</h2><p className="muted">{register?'Choose a course to start your learning journey.':'Sign in to pick up where you left off.'}</p><form onSubmit={submit} className="vstack">
 {register&&<label>Full name<input name="name" required minLength="2" maxLength="100" autoComplete="name"/></label>}
 <label>Email address<input name="email" type="email" required autoComplete="email" placeholder="you@example.com"/></label>
 <PasswordField key={register?'register':'login'} register={register}/>
 {register&&<><Select label="Training program" value={course} options={cfg.courses} onChange={C}/><Select label="Starting skill level" value={level} options={levels} onChange={L}/></>}
 <ErrorBox error={error}/><Button disabled={busy}>{busy?'Please wait…':register?'Create account':'Sign in'}</Button></form>
 <p className="auth-switch">{register?'Already enrolled?':'New to Eduleem?'} <button type="button" className="link" onClick={()=>{S(!register);E('')}}>{register?'Sign in':'Create an account'}</button></p>
 {cfg.demo&&<div className="demo-box"><span className="eyebrow">TRY WITH SAMPLE DATA</span><div className="cluster"><Button variant="secondary" icon={null} disabled={busy} onClick={()=>demo('student')}>Student demo</Button><Button variant="secondary" icon={null} disabled={busy} onClick={()=>demo('trainer')}>Trainer demo</Button></div></div>}</div></section></main>
}
function Pill({children,tone=''}){return <span className={'pill '+tone}>{children}</span>}
function SectionTitle({tag,title,description}){return <div className="section-title"><p className="eyebrow">{tag}</p><h1>{title}</h1><p className="muted">{description}</p></div>}
const pretty=n=>n==null?'—':n+'%';
function Metric({label,value,sub,icon,tone}){return <div className="metric"><div className={'tile '+tone}><I n={icon} size={19}/></div><div className="metric-label">{label}</div><strong>{value}</strong><small>{sub}</small></div>}
function Performance({items=[]}){
 return <div className="performance">{items.length?items.map(r=><div className="performance-row" key={r.topic}><div><span>{r.topic}</span><b>{r.score}%</b></div><div className="track" role="progressbar" aria-label={r.topic} aria-valuenow={r.score}><i className={r.score<65?'needs':r.score>=80?'good':''} style={{width:r.score+'%'}}/></div></div>):<p className="empty">Complete an assessment to see how you’re doing by topic.</p>}</div>
}
function Overview({user,data,go}){
 const weak=data?.weak?.[0];
 return <><section className="hero"><Orbit/><div className="hero-copy"><div className="hero-label"><span/> YOUR LEARNING JOURNEY</div><h1>Keep learning,<br/>{user.name.split(' ')[0]}<em>.</em></h1><p>A little practice today goes a long way. Pick up where you left off or explore something new.</p><Button onClick={()=>go('tutor')} icon="sparkle">Ask the AI Tutor</Button></div></section>
 <div className="section-line"><h2>Learning snapshot</h2><Pill tone="green">{user.course}</Pill></div>
 <div className="metrics"><Metric icon="book" tone="peach" label="Course coverage" value={pretty(data?.progress)} sub="Topics assessed"/><Metric icon="target" tone="mint" label="Average score" value={pretty(data?.average)} sub="Across your assessments"/><Metric icon="quiz" tone="lilac" label="Assessments taken" value={data?.attempts??'—'} sub="Completed so far"/><Metric icon="sparkle" tone="sand" label="Strong topics" value={data?.mastered??'—'} sub="Topic score of 80% or higher"/></div>
 <div className="columns"><section className="card"><div className="cardhead"><div><p className="eyebrow">YOUR PERFORMANCE</p><h2>Topic breakdown</h2></div><button onClick={()=>go('skills')} className="icon-btn" aria-label="View skill gaps"><I n="up" size={17}/></button></div><Performance items={data?.topics}/></section>
 <section className="card focus"><div className="cardhead"><div><p className="eyebrow">NEXT BEST STEP</p><h2>{weak?'Make your next move':'Find your starting point'}</h2></div><span className="tile peach"><I n="target"/></span></div><p className="muted">{weak?<><b>{weak.topic}</b> is your lowest-scoring topic at <b>{weak.score}%</b>. Start there to improve your course results.</>:'Take a short assessment to see which topics you should focus on first.'}</p><Button variant="secondary" onClick={()=>go(weak?'skills':'assess')}>{weak?'Build my study plan':'Start an assessment'}</Button></section></div>
 <section className="card"><div className="cardhead"><div><p className="eyebrow">HISTORY</p><h2>Recent assessments</h2></div></div>{data?.recent?.length?<div>{data.recent.map((r,i)=><div className="history-row" key={i}><span className="tile peach"><I n="quiz" size={17}/></span><b>{r.topic}</b><span className="muted">{dateLabel.format(new Date(r.created*1000))}</span><Pill tone={r.score<65?'orange':'green'}>{r.score}%</Pill></div>)}</div>:<p className="empty">Your completed assessments will appear here.</p>}</section></>
}
function References({items=[]}){
 if(!items.length)return null;
 return <div className="refs"><p className="eyebrow">COURSE REFERENCES</p>{items.map((r,i)=><details key={i}><summary><span className="refnum">{i+1}</span><span><b>{r.title}</b><small>{r.source} · Page {r.page}</small></span></summary><blockquote>{r.excerpt}</blockquote></details>)}</div>
}
function Tutor({user,data}){
 const [input,Q]=useState(''),[threads,T]=useState([]);
 const {busy,error,run}=useAction();
 const suggestions=user.course==='Google Cloud Administrator'?['Explain Google Cloud VPC networks','What is Private Service Connect?','Explain service accounts']:user.course==='DevOps'?['Compare Docker and Kubernetes','Explain the control plane','What is a readiness probe?']:(data?.available||[]).slice(0,3).map(t=>'Explain '+t);
 function ask(q){q=q.trim();if(q.length<2||busy)return;Q('');run(async()=>{const result=await api('/tutor','POST',{query:q});T(t=>[...t,{q,...result}]);});}
 return <><SectionTitle tag="LEARNING TOOLS" title="AI Tutor" description="Ask a question and see the course material behind each answer."/><section className="card chat">
 <div className="cardhead"><div className="cluster"><span className="tile peach"><I n="sparkle"/></span><div><h2>Eduleem Tutor</h2><p className="muted small">{user.course}</p></div></div><Pill tone="green">Course sources only</Pill></div>
 {!threads.length&&<div className="chat-empty"><span className="tile peach"><I n="sparkle" size={26}/></span><h2>What are you learning today?</h2><p className="muted">Ask about a concept, compare two ideas, or explore the course notes.</p><div className="suggestions">{suggestions.map(t=><button key={t} onClick={()=>ask(t)} disabled={busy}>{t}<I n="up" size={15}/></button>)}</div></div>}
 <div className="threads" aria-live="polite">{threads.map((t,i)=><article key={i}><p className="bubble">{t.q}</p><div className="answer"><Pill tone={t.grounded?'green':'orange'}>{t.grounded?'From your course':'Outside available sources'}</Pill><p>{t.answer}</p><References items={t.references}/></div></article>)}{busy&&<p className="muted">Looking through your course materials…</p>}</div>
 <ErrorBox error={error}/><form className="chat-input" onSubmit={e=>{e.preventDefault();ask(input)}}><input aria-label="Question for the tutor" placeholder="Ask a course question…" maxLength={1000} value={input} onChange={e=>Q(e.target.value)}/><Button aria-label="Send question" disabled={busy||input.trim().length<2} icon="send">Send</Button></form>
 </section></>
}
function Assess({data,refresh}){
 const [topic,T]=useState(data?.available?.[0]||''),[count,C]=useState('10'),[style,S]=useState('multiple-choice'),[quiz,Z]=useState(null),[answers,A]=useState({}),[result,R]=useState(null);
 const {busy,error,run,E}=useAction();
 useEffect(()=>{if(!topic&&data?.available?.length)T(data.available[0]);},[data,topic]);
 useEffect(()=>{if(result)window.scrollTo({top:0});},[result]);
 const generate=e=>{e.preventDefault();run(async()=>{Z(await api('/quizzes','POST',{topic,count:+count,style}));A({});R(null);});};
 const submit=e=>{e.preventDefault();run(async()=>{R(await api('/quizzes/'+quiz.id+'/submit','POST',{answers:quiz.questions.map((_,i)=>answers[i])}));await refresh();});};
 return <><SectionTitle tag="LEARNING TOOLS" title="Assessments" description="Practice with questions drawn from your program’s course materials."/><ErrorBox error={error}/>
 {!quiz&&<section className="card narrow"><div className="cardhead"><div><p className="eyebrow">CREATE A QUIZ</p><h2>Choose your practice</h2></div><span className="tile lilac"><I n="quiz"/></span></div><form className="vstack" onSubmit={generate}><Select label="Topic" value={topic} onChange={T} options={data?.available||[]}/><div className="form-grid"><Select label="Questions" value={count} onChange={C} options={['3','5','10']}/><Select label="Format" value={style} onChange={S} options={[[ 'multiple-choice','Multiple choice'],['scenario','Scenario-based']]}/></div><Button disabled={busy||!topic} icon="sparkle">{busy?'Preparing questions…':'Generate assessment'}</Button></form></section>}
 {quiz&&<><div className="section-line"><h2>{quiz.topic}</h2><Button variant="secondary" disabled={busy} icon={null} onClick={()=>{Z(null);R(null);E('');}}>New assessment</Button></div>{result?<><section className="card result"><p className="eyebrow">ASSESSMENT COMPLETE</p><h2>{result.score}%</h2><p>{result.points} of {result.total} correct. Your learning dashboard has been updated.</p></section>{result.review.map((q,i)=><section className="card question" key={i}><Pill tone={q.is_correct?'green':'orange'}>{q.is_correct?'Correct':'Review'}</Pill><h3>{i+1}. {q.prompt}</h3><p>Your answer: {q.options[q.selected]}</p>{!q.is_correct&&<p><b>Correct answer:</b> {q.options[q.correct]}</p>}<p className="muted">{q.explanation}</p><References items={[q.reference]}/></section>)}</>:<form className="vstack" onSubmit={submit}>{quiz.questions.map((q,i)=><fieldset key={i} className="card question"><legend>Question {i+1} of {quiz.questions.length}</legend><h3>{q.prompt}</h3>{q.options.map((o,oi)=><label className={'option '+(answers[i]===oi?'selected':'')} key={oi}><input type="radio" name={'q'+i} value={oi} checked={answers[i]===oi} onChange={()=>A({...answers,[i]:oi})}/>{o}</label>)}</fieldset>)}<Button disabled={busy||Object.keys(answers).length!==quiz.questions.length} icon="check">{busy?'Grading…':'Submit answers'}</Button></form>}</>}
 </>
}
function Steps({steps}){return <ol className="steps">{steps.map((s,i)=><li key={s.topic}><span className="step-num">{String(i+1).padStart(2,'0')}</span><div><b>{s.topic}</b><p>{s.action}</p><Pill>{s.minutes} min{s.score==null?'':` · ${s.score}% current score`}</Pill></div></li>)}</ol>}
function Skills({data,go}){
 const [plan,P]=useState(null);const {busy,error,run}=useAction();
 return <><SectionTitle tag="YOUR PROGRESS" title="Skill Gaps" description="See which topics you know well and decide what to study next."/><div className="columns"><section className="card"><h2>Topic scores</h2><p className="muted small">Scores below 65% need practice. Scores from 80% indicate a strong topic.</p><Performance items={data?.topics}/></section><section className="card"><p className="eyebrow">FOCUS AREAS</p><h2>{data?.weak?.length?data.weak.map(x=>x.topic).join(', '):'No weak topics recorded'}</h2><p className="muted">{data?.attempts?'Use your study plan to turn assessment feedback into practice.':'Take an assessment to establish your starting scores.'}</p><Button variant="secondary" onClick={()=>go('assess')}>Practice a topic</Button></section></div>
 <section className="card"><div className="cardhead"><div><p className="eyebrow">PERSONALIZED RECOMMENDATIONS</p><h2>Your study plan</h2></div><Button disabled={busy} onClick={()=>run(async()=>P((await api('/plan','POST',{})).steps))} icon="sparkle">{busy?'Building plan…':'Generate plan'}</Button></div><ErrorBox error={error}/>{plan?<Steps steps={plan}/>:<p className="muted">Build a sequence based on your course and assessment results.</p>}</section></>
}
function CareerPractice({data}){
 const [role,R]=useState(''),[topic,T]=useState(''),[q,Q]=useState(null),[answer,A]=useState(''),[feedback,F]=useState(null),[plan,P]=useState(null);
 const {busy,error,run}=useAction();
 const params={role,topic};
 return <><SectionTitle tag="CAREER SUCCESS" title="Career Practice" description="Rehearse technical interviews and build a preparation roadmap for your target role."/>
 <section className="card"><div className="form-grid"><label>Target job role<input value={role} maxLength={80} onChange={e=>R(e.target.value)} placeholder="e.g. Cloud Administrator"/></label><Select label="Practice topic" value={topic} onChange={T} options={[[ '', 'Any course topic'],...(data?.available||[])]}/></div><div className="cluster padtop"><Button disabled={busy} onClick={()=>run(async()=>{Q(await api('/interviews','POST',params));A('');F(null);})} icon="sparkle">Generate interview question</Button><Button variant="secondary" disabled={busy} onClick={()=>run(async()=>P({role:role||'your next role',steps:(await api('/plan','POST',params)).steps}))}>Build roadmap</Button></div><ErrorBox error={error}/></section>
 {q&&<section className="card"><p className="eyebrow">PRACTICE QUESTION</p><h2>{q.prompt}</h2><label className="padtop">Your response<textarea rows={5} value={answer} maxLength={3500} onChange={e=>A(e.target.value)} placeholder="Define the concept, then give a practical example…"/></label><Button variant="secondary" disabled={busy||answer.trim().length<15} onClick={()=>run(async()=>F(await api('/interviews/'+q.id+'/feedback','POST',{answer})))}>Get feedback</Button>
 {feedback&&<div className="feedback"><Pill tone="green">{feedback.score}% keyword coverage</Pill><p>{feedback.advice}</p><p><b>Concepts to revisit:</b> {feedback.missing.join(', ')||'None flagged by the keyword check.'}</p><References items={[feedback.reference]}/></div>}</section>}
 {plan&&<section className="card"><p className="eyebrow">LEARNING ROADMAP</p><h2>Prepare for {plan.role}</h2><Steps steps={plan.steps}/></section>}</>
}
function Trainer({cfg}){
 const [course,C]=useState(''),[data,D]=useState(null),[open,O]=useState(null),[steps,S]=useState(null);
 const {busy,error,run}=useAction();
 useEffect(()=>{D(null);let active=true;api('/trainer'+(course?'?course='+encodeURIComponent(course):'')).then(r=>{if(active)D(r)}).catch(e=>{if(active)D({error:e.message})});return()=>{active=false;};},[course]);
 const selected=data?.students?.find(s=>s.id===open);
 return <><SectionTitle tag="TRAINER WORKSPACE" title="Trainer Overview" description="Monitor course progress and find learners who could use more support."/>
 <div className="metrics trainer-metrics"><Metric icon="people" tone="peach" label="Enrolled students" value={data?.students?.length??'—'} sub="In selected programs"/><Metric icon="target" tone="mint" label="Average course coverage" value={pretty(data?.average_progress)} sub="Based on assessed topics"/><Metric icon="bars" tone="lilac" label="Students needing support" value={data?.needs_support??'—'} sub="At least one topic below 65%"/></div>
 <section className="card"><div className="cardhead"><div><p className="eyebrow">BATCH PROGRESS</p><h2>Student roster</h2></div><Select label="Filter program" value={course} onChange={v=>{C(v);O(null);S(null)}} options={[[ '', 'All programs'],...cfg.courses]}/></div><ErrorBox error={data?.error||error}/>
 {data?.students?.length?<div className="tablewrap"><table><thead><tr><th>Student</th><th>Program</th><th>Avg. score</th><th>Coverage</th><th>Status</th><th></th></tr></thead><tbody>{data.students.map(s=><tr key={s.id}><td><b>{s.name}</b><small>{s.cohort}</small></td><td>{s.course}</td><td>{pretty(s.average)}</td><td>{s.progress}%</td><td><Pill tone={s.weak.length?'orange':s.attempts?'green':''}>{s.weak.length?'Needs support':s.attempts?'On track':'No attempts'}</Pill></td><td><button className="link" onClick={()=>{O(s.id);S(null)}}>Review</button></td></tr>)}</tbody></table></div>:<p className="empty">{data?'No students in this view.':'Loading roster…'}</p>}</section>
 {selected&&<section className="card"><div className="cardhead"><div><p className="eyebrow">STUDENT DETAIL</p><h2>{selected.name}</h2><p className="muted small">{selected.email} · {selected.level}</p></div><Button variant="secondary" disabled={busy} onClick={()=>run(async()=>S((await api('/trainer/'+selected.id+'/plan')).steps))}>Review recommendations</Button></div><Performance items={selected.topics}/>{steps&&<Steps steps={steps}/>}</section>}</>
}
function Library({cfg}){
 const [course,C]=useState(cfg.courses[0]),[topic,T]=useState(''),[file,F]=useState(null),[result,R]=useState(null);
 const {busy,error,run}=useAction();
 function submit(e){e.preventDefault();if(!file)return;run(async()=>{R(null);if(file.size>5*1024*1024)throw new Error('Maximum file size is 5 MB.');const data=await new Promise((res,rej)=>{const reader=new FileReader();reader.onload=()=>res(reader.result.split(',')[1]);reader.onerror=rej;reader.readAsDataURL(file)});R(await api('/materials','POST',{course,topic,file:file.name,data}));});}
 return <><SectionTitle tag="TRAINER WORKSPACE" title="Course Library" description="Add trusted sources that the tutor and assessments can use."/><form onSubmit={submit} className="card narrow vstack"><div className="cardhead"><h2>Upload course material</h2><span className="tile peach"><I n="upload"/></span></div><Select label="Training program" value={course} onChange={C} options={cfg.courses}/><label>Topic name<input required minLength={2} maxLength={100} placeholder="e.g. GCP Networking" value={topic} onChange={e=>T(e.target.value)}/></label><label className="drop"><I n="upload"/><span>Choose a PDF, text, or Markdown file (up to 5 MB).</span><input required type="file" accept=".pdf,.txt,.md" onChange={e=>F(e.target.files[0])}/></label><Button disabled={busy} icon="upload">{busy?'Processing…':'Upload material'}</Button><ErrorBox error={error}/>{result&&<div className="notice" role="status"><I n="check"/>{result.file}: {`${result.chunks} searchable chunk(s) indexed`}.</div>}</form></>
}
function Profile({user,cfg,onUser}){
 const [course,C]=useState(user.course),[level,L]=useState(user.level),[name,N]=useState(user.name),[saved,S]=useState(false);
 const {busy,error,run}=useAction();
 return <><SectionTitle tag="ACCOUNT" title="Your profile" description="Update your name, training program and starting skill level."/><form className="card narrow vstack" onSubmit={e=>{e.preventDefault();S(false);run(async()=>{onUser(await api('/me','PUT',{course,level,name}));S(true)})}}><label>Name<input required minLength={2} maxLength={100} value={name} onChange={e=>N(e.target.value)}/></label><label>Email<input value={user.email} disabled/></label><Select label="Training program" options={cfg.courses} value={course} onChange={C}/><Select label="Skill level" options={levels} value={level} onChange={L}/><Button disabled={busy} icon="check">Save profile</Button><ErrorBox error={error}/>{saved&&<div className="notice" role="status">Profile updated.</div>}</form></>
}
function Workspace({user,cfg,onUser}){
 const isTrainer=user.role==='trainer',nav=isTrainer?trainerNav:studentNav;
 const [page,P]=useState(nav[0][0]),[data,D]=useState(null),[error,E]=useState(''),[menu,M]=useState(false);
 const go=id=>{P(id);M(false);window.scrollTo({top:0});};
 const refresh=async()=>{try{D(await api('/dashboard'));E('')}catch(e){E(e.message)}};
 useEffect(()=>{if(!isTrainer){D(null);refresh()}},[user.course]);
 const logout=async()=>{try{await api('/logout','POST');onUser(null)}catch(e){E(e.message)}};
 const title=[...nav,['profile','Your profile']].find(n=>n[0]===page)?.[1];
 return <div className="workspace"><aside className={menu?'sidebar sidebar-open':'sidebar'}>{brand}<div className="nav-caption">WORKSPACE</div><nav aria-label="Workspace navigation">{nav.map(([id,label,icon])=><button key={id} className={page===id?'active':''} aria-current={page===id?'page':undefined} onClick={()=>go(id)}><I n={icon} size={19}/>{label}</button>)}</nav><div className="sidebar-bottom"><div className="mode"><span className="status-dot"/><div><b>{cfg.demo?'Demo workspace':'Eduleem workspace'}</b><small>{data?.provider==='gcp'?'Google Cloud AI connected':data?.provider==='ollama'?'Local model enabled':cfg.demo?'Sample data available':'Course learning tools'}</small></div></div>{!isTrainer&&<button className="sidebar-link" onClick={()=>go('profile')}><I n="user" size={18}/>Your profile</button>}<button className="sidebar-link" onClick={logout}><I n="logout" size={18}/>Sign out</button></div></aside>
 <div className="main"><header className="topbar"><div className="breadcrumbs"><button className="icon-btn menu-btn" onClick={()=>M(!menu)} aria-label="Toggle menu"><I n="menu"/></button><span>Workspace</span><span className="divider">/</span><b>{title}</b></div><div className="profile-chip"><span className="avatar">{user.name.split(/\s+/).slice(0,2).map(n=>n[0]).join('')}</span><span><b>{user.name}</b><small>{isTrainer?'Trainer':'Student'}</small></span></div></header>
 <main className="content"><ErrorBox error={error}/><div key={user.course+page} className="view">
 {page==='overview'&&<Overview user={user} data={data} go={go}/>}
 {page==='tutor'&&<Tutor user={user} data={data}/>}
 {page==='assess'&&<Assess data={data} refresh={refresh}/>}
 {page==='skills'&&<Skills data={data} go={go}/>}
 {page==='career'&&<CareerPractice data={data}/>}
 {page==='trainer'&&<Trainer cfg={cfg}/>}
 {page==='library'&&<Library cfg={cfg}/>}
 {page==='profile'&&<Profile user={user} cfg={cfg} onUser={onUser}/>}
 </div><footer>EDULEEM AI <span>·</span> LEARNING WORKSPACE</footer></main></div></div>
}
function App(){
 const [cfg,C]=useState({courses:initialCourses,demo:false}),[user,U]=useState(undefined);
 useEffect(()=>{Promise.all([api('/config').catch(()=>null),api('/me').catch(()=>null)]).then(([c,u])=>{if(c)C(c);U(u)});},[]);
 if(user===undefined)return <div className="loading">{brand}<p>Opening your learning workspace…</p></div>;
 return user?<Workspace user={user} cfg={cfg} onUser={U} key={user.id}/>:<Auth cfg={cfg} onUser={U}/>;
}
createRoot(document.getElementById('root')).render(<App/>);

