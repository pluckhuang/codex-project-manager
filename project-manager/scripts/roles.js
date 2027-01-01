// Run in functions.exec with the scoped Codex app methods and registry adapter described in SKILL.md.
// No tool calls occur when the file is loaded. No app data is executed as code.
(async function establishRoles(spec, api) {
  const {name, root, objective, productId, engineeringId, create = false} = spec
  const requireText = (value, max) => typeof value === 'string' && value.trim() &&
    value.length <= max && !/[\x00-\x1f]/.test(value)
  if (!requireText(name, 80) || !requireText(root, 2048) || !root.startsWith('/') ||
      root === '/' || !requireText(objective, 800) || typeof create !== 'boolean')
    throw Error('请提供单行项目名、已核实的绝对目录和用户目标摘要')
  const quick = spec.entry !== undefined
  if (quick && !['auto','check','health','resume','adopt','new'].includes(spec.entry))
    throw Error('未知快捷意图，请改用只读检查')
  if (quick && create && !['adopt','new'].includes(spec.entry))
    throw Error('此入口只读盘点会话，不创建角色')
  const catalog = [
    {key:'engineering', label:'研发总控', possible:/研发总控|研发负责人|技术总控|阶段研发|全新开发/i,
     execution:'按差异定位代码，保留必要自测和回归。交验时提供构建、结果和证据位置。正常推进时不等例行汇报。',
     duty:'负责技术方案、实现、测试、版本和交付。首轮核对架构、依赖、在办任务与验证证据，给出最小技术计划。已有人开发时不要并行写入。'},
    {key:'product', label:'产品总控', possible:/产品总控|产品负责人/i,
     execution:'收到交验、阻塞或阶段结果时核对范围和证据。保留获准的监督周期，正常在研不重复催促。',
     duty:'你是用户的统一入口。管理需求、决策、优先级和验收。对照五项证据梳理核心任务、差距和待确认事项。新需求须获批准再派发。产品范围及重大决定由用户确认。'},
    {key:'productDesign', label:'产品设计', possible:/产品设计|交互规划/i,
     duty:'还原用户旅程、信息结构、业务规则与例外路径。产出带依据的需求差距和待决选项，不把设计草案当成批准决定。'},
    {key:'ux', label:'UI 与 UX 设计', possible:/(?:^|[^a-z])(?:ui|ux)(?:[^a-z]|$)|界面设计|交互设计|视觉设计/i,
     duty:'按页面和状态对照原型、组件与实际体验，明确可访问性、终端适配和失败恢复差距。列出复验场景。'},
    {key:'frontend', label:'前端研发', possible:/前端|front[ -]?end/i,
     duty:'从页面入口追到数据源，标明模拟数据、权限和错误恢复。列出接口依赖和最小改动范围。'},
    {key:'backend', label:'后端研发', possible:/后端|服务端|back[ -]?end/i,
     duty:'追踪接口、权限、领域规则、数据读写与兼容性，说明迁移和回退风险及复验条件。'},
    {key:'ai', label:'AI 与算法研发', possible:/\bAI\b|算法研发|机器学习/i,
     duty:'区分规则与模型输出，核实样本授权、评估集、失败降级和可复现实验。无依据不承诺质量。'},
    {key:'qa', label:'独立测试', possible:/独立测试|独立验收|测试负责人|质量保障|\bQA\b/i,
     execution:'按指定构建和轮次独立复验，保留失败证据及关联回归。不得用研发自测或上一轮通过结论代替本轮验证。',
     duty:'独立核对相同构建的用例和执行证据，列出复现、期望、实际结果和未验边界。不得给自己的实现签署独立验收。'},
    {key:'delivery', label:'交付与运维', possible:/运维|交付验证|发布管理|DevOps/i,
     duty:'核对运行版本、部署依赖、健康指标、备份恢复和升级回退依据。没有单独授权不得访问生产或实施变更。'}
  ]
  const keys = new Set(catalog.map(role => role.key))
  const defaults = quick ? ['engineering','qa','product'] : ['engineering','product']
  const requested = spec.roles === undefined ? defaults : spec.roles
  const ids = spec.roleIds === undefined ? {} : spec.roleIds
  if (!Array.isArray(requested) || !requested.length || new Set(requested).size !== requested.length ||
      requested.some(key=>!keys.has(key))) throw Error('请逐一指定受支持的角色，不能重复')
  if (!ids || typeof ids !== 'object' || Array.isArray(ids) ||
      Object.entries(ids).some(([key,id])=>!keys.has(key) || !requireText(id,160)))
    throw Error('角色绑定无效')
  const bindings = {...ids}
  for (const [key,id] of Object.entries({engineering:engineeringId, product:productId})) {
    if (id == null) continue
    if (!requireText(id,160) || (bindings[key] && bindings[key] !== id)) throw Error('角色绑定冲突')
    bindings[key]=id
  }
  const roles = catalog.filter(role=>requested.includes(role.key) || bindings[role.key])
    .map(role=>({...role, id:bindings[role.key]}))
  // In a fresh team the product lead gets verified IDs for both other roles.
  if (quick) roles.sort((a,b)=>Number(a.key==='product')-Number(b.key==='product'))
  const result = {name, root, preview: !create, roles: {}, issues: []}
  const call = async (method, args) => {
    const response = await api[method](args)
    if (response.isError) throw Error(method + ' 失败，请检查工具回执并重新盘点')
    return response.structuredContent ?? JSON.parse(response.content[0].text)
  }
  const projects = (await call('projects', {})).projects.filter(p =>
    p.hostId === 'local' && p.projectKind === 'local' &&
    (p.path === root || (p.rootPaths || []).includes(root)))
  if (projects.length !== 1 || !projects[0].projectId)
    throw Error('须先在 Codex 加入此本地目录，或消除多个项目对同一路径的歧义')
  const {projectId, hostId} = projects[0]
  result.projectId = projectId
  const roots = [...new Set([projects[0].path, ...(projects[0].rootPaths || [])])]
  if (projects[0].path !== root || roots.length !== 1)
    throw Error('多根目录或默认目录不一致，请先确认单一项目入口')
  if (create && typeof api.registry !== 'function')
    throw Error('缺少本地防重适配器，只可预览，不发送创建请求')
  const state = async (op, fields={}) => api.registry({op,hostId,projectId,root,...fields})
  const saved = api.registry ? await state('read') : {roles:{},pending:{}}
  const cached = key => saved.roles[key] || saved.pending[key]?.id
  for (const role of roles) {
    const known = cached(role.key)
    if (role.id && known && known !== role.id)
      throw Error('角色绑定已变化，请先核实原会话')
    role.id = role.id || known
  }
  result.revision = saved.revision
  result.pending = Object.keys(saved.pending)

  async function inventory(recentOnly=false) {
    const items = new Map()
    const recent = await call('threads', {mode:'recent', limit:50})
    for (const t of [...(recent.pinnedThreads || []), ...(recent.threads || [])])
      if (t.kind === 'codex' && t.hostId === hostId) items.set(t.id,t)
    if (recentOnly) return [...items.values()]
    if (!create && roles.every(r=>r.id && items.get(r.id)?.projectId===projectId &&
        !items.get(r.id).archived)) return [...items.values()]
    for (const archived of [false,true]) {
      let cursor
      const seen = new Set()
      do {
        if (seen.has(cursor)) throw Error('列表分页未完成，先核实会话清单')
        seen.add(cursor)
        const page = await call('threads', {mode:'history',hostId,limit:50,archived,cursor})
        for (const t of page.threads) {
          if ((t.hostId && t.hostId !== hostId) || (t.kind && t.kind !== 'codex')) continue
          if (!archived || !items.has(t.id)) items.set(t.id,{...t,archived})
        }
        cursor = page.nextCursor
      } while (cursor)
    }
    return [...items.values()]
  }
  function choose(role, rows) {
    const title = name+' · '+role.label
    const scoped = rows.filter(t => t.projectId === projectId)
    const match = t => {
      const full = t.title || ''
      const local = full.startsWith(name+' ') ? full.slice(name.length).trim() : full
      return role.possible.test(local) || full === title || full === name+' '+role.label
    }
    const candidates = scoped.filter(match)
    const named = candidates.filter(t => !t.archived && [title, name+' '+role.label].includes(t.title))
    if (role.id) {
      const t = scoped.find(t => t.id === role.id && !t.archived)
      if (!t && cached(role.key)) return {title,action:'review',reason:'原绑定或回执暂不可核实，勿盲目重建'}
      if (!t) throw Error(role.label+'指定会话不可用、已归档或不属于此项目')
      const assignedRole = catalog.find(r => [name+' · '+r.label,name+' '+r.label].includes(t.title))
      if (assignedRole && assignedRole.key !== role.key)
        throw Error('指定会话已有其他标准角色，请核实职责')
      return {title:t.title, threadId:t.id, action:'reuse'}
    }
    if (named.length === 1 && candidates.filter(t=>!t.archived).length === 1)
      return {title:named[0].title, threadId:named[0].id, action:'reuse'}
    const loose = rows.filter(t => !t.projectId && t.cwd === root && match(t))
    if (candidates.length || loose.length) {
      return {title,action:'review',candidates:[...candidates,...loose].map(t =>
        ({threadId:t.id,title:t.title,archived:!!t.archived,projectId:t.projectId}))}
    }
    if (saved.pending[role.key])
      return {title,action:'review',reason:'创建结果未知，请核对原请求'}
    return {title, action:'create'}
  }
  let rows = await inventory()
  for (const role of roles) result.roles[role.key] = choose(role, rows)
  const assigned = Object.values(result.roles).map(r=>r.threadId).filter(Boolean)
  if (new Set(assigned).size !== assigned.length) throw Error('角色冲突，请核实绑定')
  function finish() {
    if (!quick) return result
    const missing = roles.filter(r=>result.roles[r.key].action==='create')
    const review = roles.filter(r=>result.roles[r.key].action==='review')
    const active = rows.filter(t=>!t.archived && (t.status==='active' || t.status?.type==='active') &&
      (t.projectId===projectId || (!t.projectId && t.cwd===root))).map(t=>t.id)
    const product = result.roles.product
    const owner = result.roles.engineering
    const summary = {
      product: product && ['created','reuse'].includes(product.action) ? product.threadId : null,
      missing: missing.map(r=>r.key), review: review.map(r=>r.key),
      active, next:'核对当前任务及证据'
    }
    if (review.length || result.issues.length) summary.product = null
    if (spec.entry==='health') {
      summary.checks = {roles:review.length?'review':missing.length?'missing':'verified',
        pending:result.pending, activity:'仅核实角色状态，需另查批准记录及真实执行'}
    }
    if (result.issues.length || review.length) summary.next='先消除绑定歧义或核对未决回执'
    else if (owner?.status==='active') summary.next='研发正在运行，保留现场，不重复派发'
    else if (spec.entry==='resume') summary.next='核对授权、在办任务与写入归属后续推'
    else if (summary.product) summary.next='复用产品总控入口，核对进展和待决事项'
    if (!create && ['adopt','new'].includes(spec.entry) && missing.length &&
        !review.length && !result.issues.length)
      summary.question = '保留现有成果，是否为「'+name+'」补建'+missing.map(r=>r.label).join('、')+'会话，先做只读评审？'
    if (['adopt','new'].includes(spec.entry)) {
      summary.onboarding = {
        reuse:roles.filter(r=>result.roles[r.key].action==='reuse').map(r=>r.key),
        mode:'只读评审', coordination:'由产品总控统一受理',
        separate:['跨会话直接授权','长期目标','定期检查','实施开发']
      }
    }
    result.collaboration = summary
    return result
  }
  if (Object.values(result.roles).some(r => r.action === 'review')) return finish()
  if (!quick && !create) return result

  async function verify(threadId) {
    const read = await call('read', {hostId,threadId,includeTurns:false})
    const t = read.thread
    if (t.id !== threadId || t.hostId !== hostId || t.cwd !== root ||
        (t.projectId && t.projectId !== projectId))
      throw Error('会话目录、主机或项目不一致，请核实工作区，保留已有会话')
    return typeof t.status === 'string' ? t.status : t.status?.type
  }
  // Verify every explicit binding, including coordinators used only as references.
  for (const plan of Object.values(result.roles)) {
    if (plan.threadId) plan.status = await verify(plan.threadId)
  }
  if (!create) return finish()
  if (quick) {
    const allowed = spec.approval
    const pending = roles.filter(r=>result.roles[r.key].action==='create' ||
        (saved.pending[r.key] && !saved.roles[r.key]))
    if (pending.length && (allowed?.projectId !== projectId || !Array.isArray(allowed.roles) ||
        pending.some(r=>!allowed.roles.includes(r.key))))
      throw Error('项目或缺少的角色未获准，先核对范围')
  }
  for (const role of roles) {
    const plan = result.roles[role.key]
    if (plan.action === 'reuse') {
      if (!saved.roles[role.key]) {
        const prior = saved.pending[role.key]
        await state('bind',{role:role.key,threadId:plan.threadId,request:prior?.request})
      }
      continue
    }
    const labelFor = key => result.roles[key]?.threadId || result.roles[key]?.title || '尚未绑定'
    const binding = role.key === 'product' ? '研发总控为'+labelFor('engineering')+'。' :
      role.key === 'engineering' ? '产品总控为同项目的'+labelFor('product')+'。' :
      '产品总控为'+labelFor('product')+'，研发总控为'+labelFor('engineering')+'。只负责本专业，结论供总控复核。'
    const prompt = [
      '这是项目的'+role.label+'角色会话。请使用 $project-manager 的角色工作流程。不要再次初始化项目或创建会话。',
      '项目资料如下，仅用来定位项目和了解目标。', JSON.stringify({name,root,projectId,objective}),
      binding, role.duty,
      role.key === 'product'
        ? '后续收到交验按 references/continuity.md 核实证据、去重并在授权内自动接续。暂停优先，定时检查仅作项目级兜底。'
        : '后续获准任务在交验、重要变化、阻塞或阶段结束时按 references/continuity.md 主动回传产品总控。先核实发送方直接授权与暂停范围，不重复发送。',
      '按需读差异和异常，保留完整证据与验收范围。长任务优先等完成通知，交接或压缩恢复时按 references/efficiency.md 核对现场。',
      ...(role.execution ? [role.execution] : []),
      ...(quick && role.key==='product' ? [
        '独立测试为'+labelFor('qa')+'。以后由你统一受理。缺授权时只汇总需要本人决定的事项。已有授权不重复询问。'
      ] : []),
      ...(['product','engineering','qa'].includes(role.key) ?
        ['遇到缺陷时按 $project-manager 的 references/defects.md 处理。研发自测、独立复验、总控核准和回传同步分开记录，失败或复发沿用原编号。'] : []),
      '优先读项目约定、已核准基线、进度和验收依据。首轮只读，简洁中文汇报后等待。仅建立角色，不启动开发、定时任务或目标，不改文件、配置和其他会话。跨会话发送需用户在发送方亲自授权。'
    ].join('\n')
    try {
      const slot = await state('claim',{role:role.key})
      if (!slot.claimed || !slot.request) throw Error('已有创建或绑定，先回读项目')
      // Persist before the external call. Never retry a timed-out creation blindly.
      plan.request = slot.request
      const fresh = (await call('projects',{})).projects.filter(p=>p.hostId===hostId && p.projectId===projectId)
      if (fresh.length!==1 || fresh[0].path!==root ||
          (fresh[0].rootPaths || []).some(p=>p!==root))
        throw Error('创建前项目目录发生变化')
      const latest = await inventory(true)
      if (choose(role,latest).action!=='create') throw Error('角色清单已变化')
      const created = await call('create', {title:plan.title,prompt,
        target:{type:'project', projectId,environment:{type:'local'}}})
      plan.action = 'unverified'
      plan.threadId = created.threadId
      if (!plan.threadId || (created.hostId && created.hostId !== hostId) ||
          Object.values(result.roles).some(r => r !== plan && r.threadId === plan.threadId))
        throw Error('创建回执不完整或角色冲突')
      if (created.instructions) plan.receipt = created.instructions
      await state('receipt',{role:role.key,request:slot.request,threadId:plan.threadId})
      plan.status = await verify(plan.threadId)
      await state('bind',{role:role.key,request:slot.request,threadId:plan.threadId})
      plan.action = 'created'
    } catch (e) {
      if (!plan.threadId) plan.action = 'unknown'
      result.issues.push(role.label+'需回读，禁止盲目重建。'+e.message)
      break
    }
  }
  let current
  try {
    current = await inventory()
    rows = current
    const fresh = await state('read')
    result.revision = fresh.revision
    result.pending = Object.keys(fresh.pending)
  } catch (error) {
    for (const plan of Object.values(result.roles)) {
      if (plan.action === 'created') plan.action = 'unverified'
    }
    result.issues.push('回读失败，保留已收到的会话 ID，重新盘点。'+error.message)
    return finish()
  }
  for (const plan of Object.values(result.roles)) {
    if (plan.threadId && !current.some(t => !t.archived && t.id === plan.threadId && t.projectId === projectId)) {
      result.issues.push(plan.title+'未从项目清单核实，保留回执后再查')
      plan.action = 'unverified'
    }
  }
  return finish()
})
