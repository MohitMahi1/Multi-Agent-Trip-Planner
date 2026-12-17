// Splits a Markdown plan into sections by its top-level headings
// ("# " or "## "). Sub-headings ("### ") stay inside their section body.
export function splitSections(markdown) {
  const text = typeof markdown === 'string' ? markdown.replace(/\r\n/g, '\n').trim() : ''

  if (!text) {
    return []
  }

  const sections = []
  let current = { title: '', lines: [] }

  function pushCurrent() {
    const body = current.lines.join('\n').trim()
    if (current.title || body) {
      sections.push({ title: current.title, body })
    }
  }

  for (const line of text.split('\n')) {
    const match = /^#{1,2}\s+(.*)$/.exec(line)

    if (match) {
      pushCurrent()
      current = { title: match[1].trim(), lines: [] }
    } else {
      current.lines.push(line)
    }
  }

  pushCurrent()

  return sections
}

// Finds the first section whose title contains one of the given words.
export function findSection(sections, names) {
  const wanted = names.map((name) => name.toLowerCase())

  return (
    sections.find((section) => {
      const title = section.title.toLowerCase()
      return wanted.some((name) => title.includes(name))
    }) || null
  )
}
