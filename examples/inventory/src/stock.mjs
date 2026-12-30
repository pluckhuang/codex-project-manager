const rows = []
export function receive(item) { rows.push(item) }
export function all() { return rows.slice() }
