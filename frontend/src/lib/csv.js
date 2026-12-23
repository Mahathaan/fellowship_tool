// Save rows as a CSV the viewer can open in Excel or Google Sheets.
export function downloadCsv(filename, header, rows) {
  const cell = (v) => {
    const s = v === null || v === undefined ? '' : String(v)
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
  }
  const text = [header, ...rows].map((r) => r.map(cell).join(',')).join('\r\n')
  // A byte-order mark so Excel reads Hindi names correctly.
  const blob = new Blob(['﻿' + text], { type: 'text/csv;charset=utf-8' })
  saveBlob(filename, blob)
}

export function saveBlob(filename, blob) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
