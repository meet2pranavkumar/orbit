import { blank, type Profile, type Row } from './model'

export function siteFiles(base: string) {
  const root = new URL('.', base)
  return {
    feed: new URL('feed.json', root).href,
    key: (name: string) => 'orbit:' + root.pathname + ':' + name,
  }
}

function secureLink(value: unknown): boolean {
  if (typeof value !== 'string') return false
  try {
    const link = new URL(value)
    return link.protocol === 'https:' && !link.username && !link.password
  } catch {
    return false
  }
}

export function readSaved(value: unknown): Row[] {
  if (!Array.isArray(value)) return []
  return value.filter(r => r && [0,1,2,3,4].includes(r.k) && secureLink(r.u)
    && (!r.info || secureLink(r.info)) && ['t','x','tag','l','d'].every(k => typeof r[k] === 'string')
    && (!r.skills || Array.isArray(r.skills)) && (!r.alt || Array.isArray(r.alt)))
}

export function readProfile(value: Partial<Profile> | null): Profile {
  if (!value || !Array.isArray(value.skills) || !Array.isArray(value.done)
    || !value.checks || typeof value.checks !== 'object') return blank
  return { skills: value.skills.filter(s => typeof s === 'string'), checks: value.checks,
    done: value.done.filter(s => typeof s === 'string') }
}
