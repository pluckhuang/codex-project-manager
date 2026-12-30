// Local desktop adapter. Only a fixed command and encoded JSON cross the shell.
(async function registryClient(query, run) {
  const payload = encodeURIComponent(JSON.stringify(query)).replace(/'/g,'%27')
  if (payload.length > 64000) throw Error('本地索引请求过大，请仅保留核实所需的标识')
  const cmd = 'python3 -B "${CODEX_HOME:-$HOME/.codex}/skills/project-manager/scripts/registry.py" --encoded \'' + payload + '\''
  const response = await run({cmd, login:false, max_output_tokens:32000})
  if (response.exit_code !== 0) throw Error('本地索引操作未确认，请核实路径和写入权限，先回读再继续')
  return JSON.parse(response.output)
})
