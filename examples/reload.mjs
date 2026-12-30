import assert from 'node:assert/strict'

const first = await import('./inventory/src/stock.mjs?first')
first.receive('A')
const second = await import('./inventory/src/stock.mjs?second')
console.log('Before module reload', first.all())
console.log('After module reload ', second.all())
assert.deepEqual(first.all(), ['A'])
// This demonstration succeeds when it reproduces the missing record.
assert.deepEqual(second.all(), [])
console.log('Reproduced INV-1. The record only lived in the first module instance.')
