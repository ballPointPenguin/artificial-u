import { describe, expect, it } from 'vitest'
import { nextListenState } from './lecture-listen-state.js'

describe('nextListenState', () => {
  it('cycles unheard to partial to complete and back to unheard', () => {
    expect(nextListenState('unheard')).toBe('partial')
    expect(nextListenState('partial')).toBe('complete')
    expect(nextListenState('complete')).toBe('unheard')
  })
})
