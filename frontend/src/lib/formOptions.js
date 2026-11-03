// Choice lists Nyaaya edits in the desk (Engagement Kind, Participant Profile, Case Type, Video Topic).
// Kept on the phone so the form still works with no signal.
import { reactive } from 'vue'
import { call } from '../api'

const KEY = 'form-options'

function cached() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '{}')
  } catch {
    return {}
  }
}

export const formOptions = reactive({ kind_of_engagement: [], participants_profile: [], case_type: [], video_topic: [], ...cached() })

export async function loadFormOptions() {
  try {
    const fresh = await call('fellowship_tool.nyaaya_fellowship.pwa.form_options', null, { get: true })
    Object.assign(formOptions, fresh)
    localStorage.setItem(KEY, JSON.stringify(fresh))
  } catch {
    // Offline: the last lists seen are the ones to use.
  }
}
