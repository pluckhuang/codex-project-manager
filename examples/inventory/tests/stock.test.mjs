import {receive,all} from "../src/stock.mjs"
import assert from "node:assert/strict"
receive("A")
assert.deepEqual(all(),["A"])
