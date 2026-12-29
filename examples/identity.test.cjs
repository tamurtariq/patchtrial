const { test } = require('node:test')
const assert = require('node:assert/strict')

test('response belongs to the requested worktree', async () => {
  const port = process.env.TRIAL_PORT
  const response = await fetch('http://127.0.0.1:' + port + '/identity', {
    signal: AbortSignal.timeout(2500), redirect: 'error'
  })
  assert.equal(response.status, 200)
  // Deliberately noisy test output so the log filter has something to remove.
  for (let i = 0; i < 50; i++) console.log('progress', i)
  assert.equal(await response.text(), process.env.TRIAL_EXPECTED, 'wrong-worktree')
})
