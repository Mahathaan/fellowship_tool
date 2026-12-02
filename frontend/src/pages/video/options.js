// A video is a Video Documentation record. The file itself stays in the shared
// Drive: the fellow uploads it there and pastes the link (decided 3 Nov 2026,
// until Nyaaya settles where 500 GB a year of video should live).

export const KINDS = [
  { value: 'Explainer video', label: 'Explainer video' },
  { value: 'Feedback video', label: 'Feedback video from participants' },
  { value: 'Audio', label: 'Audio only' },
]

export function blankDraft() {
  return { kind: 'Explainer video', video_title: '', topic: '', deadline: '', raw_video_url: '', caption_suggestions: '' }
}

// Phones often copy "drive.google.com/…" without the scheme; add it.
export function normalise(value) {
  const v = String(value || '').trim()
  return v && !/^[a-z]+:\/\//i.test(v) && /^[\w-]+(\.[\w-]+)+(\/|$)/.test(v) ? `https://${v}` : v
}

// A link anyone on Nyaaya's team can open: http(s) with a host.
export function isLink(value) {
  try {
    const u = new URL(normalise(value))
    return /^https?:$/.test(u.protocol) && u.hostname.includes('.')
  } catch {
    return false
  }
}

export function check(step, d) {
  const e = {}
  if (!d.video_title.trim()) e.video_title = d.kind === 'Audio' ? 'Give the audio a title.' : 'Give the video a title.'
  if (!d.deadline) e.deadline = 'Choose your target date.'
  if (!d.raw_video_url.trim()) e.raw_video_url = d.kind === 'Audio' ? 'Paste the link to your audio.' : 'Paste the link to your video.'
  else if (!isLink(d.raw_video_url)) e.raw_video_url = 'Paste the full link, starting with https://'
  return e
}

// The link is there from the start, so the video begins at "Raw Uploaded".
export function toDoc(d, user) {
  return {
    fellow: user,
    kind: d.kind || 'Explainer video',
    video_title: d.video_title.trim(),
    topic: d.topic || '',
    deadline: d.deadline,
    raw_video_url: normalise(d.raw_video_url),
    caption_suggestions: d.caption_suggestions,
    status: 'Raw Uploaded',
  }
}
