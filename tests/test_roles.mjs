import test from "node:test"
import assert from "node:assert/strict"
import {readFileSync} from 'node:fs'
import {mkdtempSync,rmSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
const isolated=mkdtempSync(join(tmpdir(),'pm-v5-'))
let seq=0
test.after(()=>rmSync(isolated,{recursive:true,force:true}))
const setup=eval(readFileSync((process.env.TEST_SKILL || 'project-manager')+'/scripts/roles.js','utf8'))
const project={projectId:'pr1',label:'同名',projectKind:'local',path:'/demo/库存',hostId:'local'}
const spec={root:project.path,name:'库存',objective:'登记入库',create:true}
const reply=obj=>({content:[{type:'text',text:JSON.stringify(obj)}]})
const row=(id,title,over={})=>({kind:'codex',id,title,projectId:project.projectId,cwd:project.path,hostId:'local',status:{type:'idle'},...over})
function mock(initial=[]){
 const rows=initial.slice(),sent=[]
 const home=join(isolated,String(++seq))
 const api={
  registry:q=>JSON.parse(execFileSync('python3',['-B',join(process.env.TEST_SKILL || 'project-manager','scripts','registry.py')],{
    input:JSON.stringify(q),encoding:'utf8',stdio:['pipe','pipe','pipe'],env:{...process.env,CODEX_HOME:home}
  })),
  projects:async()=>reply({projects:[{...project,path:'/demo/other',projectId:'pr2'},project]}),
  threads:async q=>{
   if(q.mode==='recent')return reply({threads:[],pinnedThreads:[]})
   let filtered=rows.filter(t=>!!t.archived===q.archived)
   let n=Number(q.cursor||0)
   return reply({threads:filtered.slice(n,n+1),nextCursor:filtered.length>n+1?String(n+1):null})
  },
  read:async q=>reply({thread:rows.find(t=>t.id===q.threadId)}),
  create:async q=>{
   assert.deepEqual(q.target,{type:'project',projectId:'pr1',environment:{type:'local'}})
   sent.push(q)
   let threadId='new'+sent.length
   rows.push(row(threadId,q.title,{status:{type:'active'}}))
   return reply({threadId,hostId:'local'})
  }
 }
 return {api,rows,sent}
}
test('preview stays read-only',async()=>{
 const m=mock()
 let plan=await setup({...spec,create:false},m.api)
 assert.equal(plan.roles.product.action,'create')
 assert.equal(m.sent.length,0)
})
test('two distinct roles, correct project, binding and idempotence',async()=>{
 const m=mock([row('outside','库存 · 产品总控',{projectId:'pr2',cwd:'/demo/other'})])
 let r=await setup(spec,m.api)
 assert.deepEqual(r.issues,[])
 assert.equal(m.sent.length,2)
 assert.ok(m.sent[1].prompt.includes(r.roles.engineering.threadId))
 assert.notEqual(r.roles.product.threadId,r.roles.engineering.threadId)
 let again=await setup(spec,m.api)
 assert.equal(m.sent.length,2)
 assert.deepEqual(again.issues,[])
 assert.equal(again.roles.product.action,'reuse')
})
test('existing product, create only engineering',async()=>{
 const m=mock([row('p','库存 产品总控')])
 let r=await setup(spec,m.api)
 assert.equal(m.sent.length,1);assert.ok(m.sent[0].prompt.includes('产品总控为同项目的p'))
 assert.equal(r.roles.product.threadId,'p')
})
test('ambiguous development roles require choosing existing role',async()=>{
 const m=mock([row('p','库存 产品总控'),row('old','第一阶段研发'),row('new','第二阶段研发')])
 let r=await setup(spec,m.api)
 assert.equal(r.roles.engineering.action,'review')
 let verified=await setup({...spec,engineeringId:'new'},m.api)
 assert.equal(verified.roles.engineering.threadId,'new');assert.equal(m.sent.length,0)
})
test('archive blocks recreation',async()=>{
 const m=mock([row('p','库存 产品总控',{archived:true})])
 assert.equal((await setup(spec,m.api)).roles.product.action,'review')
 assert.equal(m.sent.length,0)
})
test('projectless current working directory needs review',async()=>{
 let m=mock([row('t','产品总控',{projectId:null})])
 assert.equal((await setup(spec,m.api)).roles.product.action,'review')
 assert.equal(m.sent.length,0)
})
test('missing registration',async()=>{
 let m=mock()
 await assert.rejects(setup({...spec,root:'/unregistered'},m.api))
 assert.equal(m.sent.length,0)
})
test('reject cross-project role, conflicting roles and cwd',async()=>{
 let m=mock([row('x','外部',{projectId:'pr2'}),row('p','库存 产品总控',{cwd:'/else'})])
 await assert.rejects(setup({...spec,engineeringId:'x'},m.api))
 await assert.rejects(setup({...spec,engineeringId:'p',productId:'p'},m.api))
 await assert.rejects(setup(spec,m.api))
 assert.equal(m.sent.length,0)
})
test('lost response after creation: scan and reuse before completing',async()=>{
 let m=mock()
 let failure=await setup(spec,{...m.api,create:async q=>{await m.api.create(q);throw Error('timeout')}})
 assert.equal(failure.issues.length,1)
 assert.equal(m.sent.length,1)
 let r=await setup(spec,m.api)
 assert.deepEqual(r.issues,[]);assert.equal(r.roles.engineering.action,'reuse')
 assert.equal(m.sent.length,2)
})
test('readback fails on second thread: never duplicate',async()=>{
 let m=mock()
 let failure=await setup(spec,{...m.api,read:q=>q.threadId==='new2'?{isError:true}:m.api.read(q)})
 assert.equal(failure.issues.length,1)
 assert.equal(failure.roles.product.threadId,'new2')
 let r=await setup(spec,m.api)
 assert.deepEqual(r.issues,[]);assert.equal(m.sent.length,2)
})
test('deny incomplete history before writes',async()=>{
 let m=mock()
 await assert.rejects(setup(spec,{...m.api,threads:async()=>reply({threads:[],nextCursor:'frozen'})}))
 assert.equal(m.sent.length,0)
})
const keys=['productDesign','ux','frontend','backend','ai','qa','delivery']
test('specialists are opt-in and never silently add core roles',async()=>{
 const m=mock()
 let r=await setup({...spec,roles:['ux','qa']},m.api)
 assert.deepEqual(Object.keys(r.roles),['ux','qa'])
 assert.equal(m.sent.length,2)
 assert.ok(m.sent.every(t=>t.target.projectId==='pr1'&&t.prompt.includes('只读')))
 assert.ok(m.sent.some(t=>t.title.includes('UI 与 UX')))
})
test('all roles are reusable with the same bindings in any input order',async()=>{
 const m=mock()
 const roles=[...keys,'product','engineering']
 const r=await setup({...spec,roles},m.api)
 assert.deepEqual(r.issues,[])
 assert.equal(m.sent.length,9)
 for (const p of m.sent.slice(2)){
  assert.ok(p.prompt.includes(r.roles.product.threadId))
  assert.ok(p.prompt.includes(r.roles.engineering.threadId))
 }
 const r2=await setup({...spec,roles:roles.reverse()},m.api)
 assert.equal(m.sent.length,9)
 assert.ok(Object.values(r2.roles).every(r=>r.action==='reuse'))
})
test('bind two existing supervisors to specialist and leave active work intact',async()=>{
 const m=mock([row('leader1','库存负责人'),row('leader2','库存研发',{status:{type:'active'}})])
 const r=await setup({...spec,roles:['backend'],roleIds:{product:'leader1',engineering:'leader2'}},m.api)
 assert.equal(m.sent.length,1)
 assert.ok(m.sent[0].prompt.includes('leader1') && m.sent[0].prompt.includes('leader2'))
 assert.equal(r.roles.engineering.action,'reuse')
})
test('explicit specialist id resolves multiple titles',async()=>{
 const m=mock([row('a','前端一期'),row('b','前端二期')])
 let r=await setup({...spec,roles:['frontend','delivery']},m.api)
 assert.equal(r.roles.frontend.action,'review')
 assert.equal(m.sent.length,0)
 r=await setup({...spec,roles:['frontend','delivery'],roleIds:{frontend:'b'}},m.api)
 assert.equal(r.roles.frontend.threadId,'b')
 assert.equal(m.sent.length,1)
})
test('bad types, roles and duplicate bindings make no writes',async()=>{
 const m=mock([row('p','库存 产品总控')])
 for(const opt of [{roles:[]},{roles:['foo']},{roles:['qa','qa']},{roleIds:{constructor:'x'}},{roles:['qa'],roleIds:{product:'p',qa:'p'}},{productId:'p',roleIds:{product:'q'}}])
  await assert.rejects(setup({...spec,...opt},m.api))
 assert.equal(m.sent.length,0)
})
test('project name containing AI does not create a false specialist conflict',async()=>{
 const m=mock()
 let r=await setup({...spec,name:'AI 助手',roles:['engineering','product','ai']},m.api)
 r=await setup({...spec,name:'AI 助手',roles:['ai']},m.api)
 assert.equal(r.roles.ai.action,'reuse')
 assert.equal(m.sent.length,3)
})
test('readback outage preserves all creation receipts',async()=>{
 const m=mock()
 const r=await setup({...spec,roles:['ux','qa']},{...m.api,threads:async q=>m.sent.length===2?{isError:true}:m.api.threads(q)})
 assert.equal(r.issues.length,1)
 assert.deepEqual(Object.values(r.roles).map(x=>x.threadId),['new1','new2'])
 assert.ok(Object.values(r.roles).every(p=>p.action==='unverified'))
})
test('one interrupted specialist creation can be reconciled',async()=>{
 const m=mock()
 const opt={...spec,roles:['ux','backend','qa']}
 const r=await setup(opt,{...m.api,create:async q=>{let c=await m.api.create(q);if(m.sent.length===2)throw Error('lost');return c}})
 assert.equal(r.issues.length,1)
 assert.equal(m.sent.length,2)
 const retry=await setup(opt,m.api)
 assert.equal(m.sent.length,3)
 assert.equal(retry.roles.qa.action,'created')
})
test('reject assignment of known supervisor as specialist',async()=>{
 const m=mock([row('p','库存 · 产品总控')])
 await assert.rejects(setup({...spec,roles:['qa'],roleIds:{qa:'p'}},m.api))
 assert.equal(m.sent.length,0)
})
test('recognize a localized UX title before creating',async()=>{
 const m=mock([row('ux1','库存 UI设计师')])
 let r=await setup({...spec,roles:['ux']},m.api)
 assert.equal(r.roles.ux.action,'review');assert.equal(m.sent.length,0)
})
test('three-session workflow only adds missing QA, preserves real owner bindings on retry',async()=>{
 const m=mock([row('a','库存 · 产品总控'),row('b','库存 · 研发总控',{status:{type:'active'}})])
 const args={...spec,roles:['product','engineering','qa']}
 const r=await setup(args,m.api)
 assert.equal(r.roles.qa.action,'created')
 assert.equal(r.roles.product.threadId,'a')
 assert.equal(r.roles.engineering.threadId,'b')
 assert.ok(m.sent[0].prompt.includes('产品总控为a，研发总控为b'))
 assert.equal((await setup(args,m.api)).roles.qa.action,'reuse')
 assert.equal(m.sent.length,1)
})
const quick={...spec,entry:'adopt',create:false}
const approved={...quick,create:true,approval:{projectId:project.projectId,roles:['engineering','qa','product']}}
test('bare or check or resume cannot create or request creation',async()=>{
 for(const entry of ['auto','check','resume']){
  const m=mock()
  const preview=await setup({...quick,entry},m.api)
  assert.equal(preview.collaboration.question,undefined)
  await assert.rejects(setup({...approved,entry},m.api))
  assert.equal(m.sent.length,0)
 }
})
test('adopt previews 3 default roles and groups question',async()=>{
 const m=mock()
 const r=await setup(quick,m.api)
 assert.deepEqual(new Set(r.collaboration.missing),new Set(['engineering','product','qa']))
 assert.ok(r.collaboration.question.includes('独立测试'))
 assert.equal(m.sent.length,0)
})
test('three default roles give product a single entry with both actual counterpart IDs',async()=>{
 const m=mock()
 const r=await setup(approved,m.api)
 assert.equal(m.sent.length,3)
 assert.equal(m.sent.at(-1).title,'库存 · 产品总控')
 assert.ok(m.sent.at(-1).prompt.includes(r.roles.engineering.threadId))
 assert.ok(m.sent.at(-1).prompt.includes(r.roles.qa.threadId))
 assert.equal(r.collaboration.product,r.roles.product.threadId)
 for(const entry of ['adopt','auto','check','resume']){
  const again=await setup({...quick,entry},m.api)
  assert.deepEqual(again.collaboration.missing,[])
  assert.equal(again.collaboration.question,undefined)
  assert.equal(again.collaboration.product,r.roles.product.threadId)
 }
 assert.equal(m.sent.length,3)
})
test('missing authorization, wrong project or stale role scope results in no creation',async()=>{
 const m=mock()
 for(const approval of [undefined,{}, {projectId:'wrong',roles:approved.approval.roles},{projectId:'pr1',roles:['qa']}]){
  await assert.rejects(setup({...approved,approval},m.api))
  assert.equal(m.sent.length,0)
 }
})
test('active engineering continues, no redundant dispatch',async()=>{
 const m=mock([row('p','库存 产品总控'),row('r','库存 研发总控',{status:{type:'active'}})])
 const r=await setup({...quick,entry:'resume'},m.api)
 assert.equal(r.roles.engineering.status,'active')
 assert.ok(r.collaboration.next.includes('不重复派发'))
 assert.equal(m.sent.length,0)
 const preview=await setup(quick,m.api)
 assert.deepEqual(preview.collaboration.missing,['qa'])
 assert.ok(!preview.collaboration.question.includes('研发总控'))
 const added=await setup({...approved,approval:{projectId:'pr1',roles:['qa']}},m.api)
 assert.equal(added.roles.qa.action,'created')
 assert.equal(m.sent.length,1)
})
test('ambiguous owners do not prompt to create more roles',async()=>{
 const m=mock([row('a','第一阶段研发'),row('b','第二阶段研发')])
 const r=await setup(quick,m.api)
 assert.deepEqual(r.collaboration.review,['engineering'])
 assert.equal(r.collaboration.question,undefined)
 assert.equal(m.sent.length,0)
})
test('user can choose only two coordinators',async()=>{
 const m=mock()
 const roles=['product','engineering']
 const r=await setup({...approved,roles,approval:{projectId:'pr1',roles}},m.api)
 assert.equal(m.sent.length,2)
 assert.equal(r.roles.qa,undefined)
})
test('a lost QA receipt does not create duplicates',async()=>{
 const m=mock()
 const r=await setup(approved,{...m.api,create:async q=>{
  const response=await m.api.create(q)
  if(m.sent.length===2)throw Error('timeout')
  return response
 }})
 assert.equal(r.issues.length,1)
 const retry=await setup(approved,m.api)
 assert.equal(retry.roles.qa.action,'reuse')
 assert.equal(retry.roles.product.action,'created')
 assert.equal(m.sent.length,3)
})
test('real V4 inventory to mock desktop, managed project no duplicate, resume without writes',async(t)=>{
 const {execFileSync}=await import('node:child_process')
 const {resolve}=await import('node:path')
 const {cpSync, mkdtempSync, rmSync}=await import('node:fs')
 const {tmpdir}=await import('node:os')
 const tmp=mkdtempSync(resolve(tmpdir(),'pm-fixture-'))
 t.after(()=>rmSync(tmp,{recursive:true,force:true}))
 cpSync('examples/inventory',tmp,{recursive:true})
 const read=word=>JSON.parse(execFileSync('python3',['-B',resolve(process.env.TEST_SKILL || 'project-manager','scripts/start.py'),word,'--root',tmp,'--name','库存'],{encoding:'utf8'}))
 const root=read('').root
 const m=mock()
 const api={...m.api,projects:async()=>reply({projects:[{...project,path:root}]}),
   read:async q=>reply({thread:{...m.rows.find(t=>t.id===q.threadId),cwd:root,status:q.threadId==='new1'?'active':'idle'}})}
 const take=read('$project-manager 接管').collaboration
 const p=await setup(take,api)
 assert.equal(p.collaboration.missing.length,3)
 assert.equal(m.sent.length,0)
 const actual=await setup({...take,create:true,approval:approved.approval},api)
 assert.equal(actual.collaboration.product,'new3')
 for(const phrase of ['$project-manager','检查','继续开发','接管当前项目']){
  const follow=await setup(read(phrase).collaboration,api)
  assert.equal(follow.collaboration.product,'new3')
  assert.equal(follow.collaboration.question,undefined)
  assert.equal(follow.roles.engineering.status,'active')
  assert.equal(m.sent.length,3)
 }
})
test('V4 ambiguous role does not return an unchecked control link',async()=>{
 const m=mock([row('x','库存 产品总控'),row('old','库存 阶段研发')])
 const r=await setup(quick,m.api)
 assert.equal(r.collaboration.product,null)
 assert.equal(m.sent.length,0)
})

test('V5 simultaneous takeover issues a single create request per role',async()=>{
 const m=mock()
 const q={...approved,roles:['qa']}
 const both=await Promise.all([setup(q,m.api),setup(q,m.api)])
 assert.equal(m.sent.length,1)
 assert.equal(both.filter(x=>x.roles.qa.action==='created').length,1)
 const next=await setup({...q,create:false},m.api)
 assert.equal(next.roles.qa.threadId,'new1')
 assert.equal(next.roles.qa.action,'reuse')
})
test('V5 secondary or ambiguous root cannot start a session',async()=>{
 for (const path of [project.path,'/other']){
  const m=mock()
  const multi={...project,path,rootPaths:[project.path,'/other']}
  await assert.rejects(setup(approved,{...m.api,projects:async()=>reply({projects:[multi]})}))
  assert.equal(m.sent.length,0)
 }
})
test('V5 recheck just before creation detects moved project',async()=>{
 const m=mock()
 let calls=0
 const r=await setup(approved,{...m.api,projects:async()=>reply({projects:[++calls===1?project:{...project,path:'/moved'}]})})
 assert.equal(m.sent.length,0)
 assert.ok(r.issues.length)
})
test('V5 missing adapter refuses real writes',async()=>{
 const m=mock()
 await assert.rejects(setup(approved,{...m.api,registry:undefined}))
 assert.equal(m.sent.length,0)
})
test('V5 timed-out create stays unresolved until reconciled',async()=>{
 const m=mock()
 let requests=0
 const api={...m.api,create:async()=>{requests++;throw Error('offline')}}
 const q={...approved,roles:['qa']}
 await setup(q,api)
 const retry=await setup(q,api)
 assert.equal(requests,1)
 assert.deepEqual(retry.collaboration.review,['qa'])
 assert.equal(retry.collaboration.question,undefined)
})
test('V5 recovery uses exact ID across rename and avoids history on a cache hit',async()=>{
 const m=mock()
 const q={...approved,roles:['qa']}
 const r=await setup(q,m.api)
 assert.deepEqual(r.collaboration.active,['new1'])
 m.rows[0].title='核验工作台'
 let history=0
 const api={...m.api,threads:async arg=>{
    if(arg.mode==='history')history++
    return reply({threads:m.rows})
 }}
 const recovered=await setup({...q,entry:'health',create:false},api)
 assert.equal(recovered.roles.qa.threadId,'new1')
 assert.equal(recovered.collaboration.checks.roles,'verified')
 assert.equal(history,0)
 m.rows.length=0
 const gone=await setup(q,m.api)
 assert.deepEqual(gone.collaboration.review,['qa'])
 assert.equal(m.sent.length,1)
})
test('V5 health cannot create or modify the registry',async()=>{
 const m=mock(),ops=[]
 const api={...m.api,registry:q=>{ops.push(q.op);return m.api.registry(q)}}
 const r=await setup({...quick,entry:'health'},api)
 assert.equal(r.collaboration.checks.roles,'missing')
 assert.equal(r.collaboration.question,undefined)
 await assert.rejects(setup({...approved,entry:'health'},api))
 assert.deepEqual(ops,['read'])
 assert.equal(m.sent.length,0)
})
test('V5 no trust if existing registration no longer matches project',async()=>{
 const m=mock()
 await setup({...approved,roles:['qa']},m.api)
 const api={...m.api,projects:async()=>reply({projects:[{...project,projectId:'pr2'}]})}
 await assert.rejects(setup({...quick,roles:['qa']},api))
 assert.equal(m.sent.length,1)
})
test('V5 desktop registry adapter handles Unicode and shell punctuation as data',async()=>{
 const {mkdirSync,copyFileSync}=await import('node:fs')
 const source=process.env.TEST_SKILL || 'project-manager'
 const registry=eval(readFileSync(join(source,'scripts/registry-client.js'),'utf8'))
 const home=join(isolated,'home with spaces')
 const target=join(home,'skills/project-manager/scripts')
 mkdirSync(target,{recursive:true})
 copyFileSync(join(source,'scripts/registry.py'),join(target,'registry.py'))
 const runner=async({cmd})=>({exit_code:0,output:execFileSync('/bin/sh',['-c',cmd],{
  encoding:'utf8',env:{...process.env,CODEX_HOME:home}
 })})
 const args={hostId:'local',projectId:'p1',root:"/mock/个人's (notes) $HOME"}
 const r=await registry({...args,op:'claim',role:'qa'},runner)
 assert.equal(r.claimed,true)
 const saved=await registry({...args,op:'read'},runner)
 assert.equal(saved.root,args.root)
 assert.equal(saved.pending.qa.request,r.request)
})

test('V5.1 routes handoff guidance to the intended roles, including specialists',async()=>{
 const m=mock()
 const roles=['product','qa','engineering','ux']
 const result=await setup({...approved,roles,approval:{projectId:'pr1',roles}},m.api)
 assert.deepEqual(result.issues,[])
 assert.equal(m.sent.length,roles.length)
 const rules={product:'监督周期',engineering:'自测和回归',qa:'本轮验证'}
 for(const key of roles){
  const request=m.sent.find(q=>q.title===result.roles[key].title)
  assert.ok(request)
  const {prompt}=request
  assert.ok(prompt.includes('首轮只读'))
  assert.ok(prompt.includes('references/efficiency.md'))
  assert.ok(prompt.includes('references/continuity.md'))
  assert.ok(prompt.includes('暂停'))
  assert.equal(prompt.includes('自动接续'),key==='product')
  assert.equal(prompt.includes('主动回传'),key!=='product')
  for(const [owner,rule] of Object.entries(rules)){
   assert.equal(prompt.includes(rule),owner===key,key+' / '+owner)
  }
 }
})

test('V5.1 resume preserves bindings, avoids transcript reads and leaves idle work alone',async()=>{
 const m=mock()
 const team=await setup(approved,m.api)
 const owner=m.rows.find(t=>t.id===team.roles.engineering.threadId)
 owner.status={type:'idle'}
 const before=structuredClone(m.rows)
 const reads=[]
 const api={
  projects:m.api.projects,
  threads:m.api.threads,
  registry:q=>{
   assert.equal(q.op,'read')
   return m.api.registry(q)
  },
  read:q=>{
   assert.equal(q.includeTurns,false)
   reads.push(q.threadId)
   return m.api.read(q)
  }
 }
 const resumed=await setup({...quick,entry:'resume'},api)
 assert.deepEqual(resumed.issues,[])
 assert.deepEqual(reads.sort(),before.map(t=>t.id).sort())
 assert.deepEqual(m.rows,before)
 assert.equal(resumed.revision,team.revision)
 assert.equal(resumed.roles.engineering.status,'idle')
 for(const [role,plan] of Object.entries(resumed.roles)){
  assert.equal(plan.threadId,team.roles[role].threadId)
  assert.equal(plan.action,'reuse')
 }
})
