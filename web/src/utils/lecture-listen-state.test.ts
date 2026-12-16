import { describe, expect, it } from 'vitest'
import { nextListenState } from './lecture-listen-state.js'

describe('nextListenState', () => {
  it('cycles unheard to complete to partial and back to unheard', () => {
    expect(nextListenState('unheard')).toBe('complete')
    expect(nextListenState('complete')).toBe('partial')
    expect(nextListenState('partial')).toBe('unheard')
  })
})
