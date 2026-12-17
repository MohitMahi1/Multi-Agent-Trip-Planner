import { createElement } from 'react'

// Very small Markdown renderer for the plan text from the backend.
// Supports: ### headings, paragraphs, bullet and numbered lists,
// pipe tables, **bold**, *italic* and `code`. It builds React elements,
// so no raw HTML is ever injected.

const INLINE_PATTERN = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)/g

function renderInline(text) {
  const parts = text.split(INLINE_PATTERN).filter((part) => part !== '')

  return parts.map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return <strong key={index}>{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return <code key={index}>{part.slice(1, -1)}</code>
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return <em key={index}>{part.slice(1, -1)}</em>
    }
    return part
  })
}

function splitTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((cell) => cell.trim())
}

function isTableSeparator(line) {
  return /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(line)
}

function parseBlocks(markdown) {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n')
  const blocks = []
  let index = 0

  while (index < lines.length) {
    const line = lines[index]
    const trimmed = line.trim()

    if (!trimmed) {
      index += 1
      continue
    }

    const heading = /^#{3,6}\s+(.*)$/.exec(trimmed)
    if (heading) {
      blocks.push({ type: 'heading', text: heading[1].trim() })
      index += 1
      continue
    }

    // Table: header row, separator row, then data rows.
    if (trimmed.startsWith('|') && index + 1 < lines.length && isTableSeparator(lines[index + 1])) {
      const header = splitTableRow(trimmed)
      const rows = []
      index += 2
      while (index < lines.length && lines[index].trim().startsWith('|')) {
        rows.push(splitTableRow(lines[index]))
        index += 1
      }
      blocks.push({ type: 'table', header, rows })
      continue
    }

    // Bullet list.
    if (/^[-*+]\s+/.test(trimmed)) {
      const items = []
      while (index < lines.length && /^[-*+]\s+/.test(lines[index].trim())) {
        items.push(lines[index].trim().replace(/^[-*+]\s+/, ''))
        index += 1
      }
      blocks.push({ type: 'list', ordered: false, items })
      continue
    }

    // Numbered list.
    if (/^\d+[.)]\s+/.test(trimmed)) {
      const items = []
      while (index < lines.length && /^\d+[.)]\s+/.test(lines[index].trim())) {
        items.push(lines[index].trim().replace(/^\d+[.)]\s+/, ''))
        index += 1
      }
      blocks.push({ type: 'list', ordered: true, items })
      continue
    }

    // Paragraph: gather lines until the next blank line or block start.
    const paragraph = []
    while (index < lines.length) {
      const next = lines[index].trim()
      if (
        !next ||
        /^#{1,6}\s+/.test(next) ||
        /^[-*+]\s+/.test(next) ||
        /^\d+[.)]\s+/.test(next)
      ) {
        break
      }
      // A pipe line after text starts a new block. A pipe line with no
      // table separator before it is just paragraph text.
      if (next.startsWith('|') && paragraph.length > 0) {
        break
      }
      paragraph.push(next)
      index += 1
    }

    // Safety: always move forward, even for an unusual line.
    if (paragraph.length === 0) {
      paragraph.push(trimmed)
      index += 1
    }

    blocks.push({ type: 'paragraph', text: paragraph.join(' ') })
  }

  return blocks
}

function MarkdownBlock({ text }) {
  if (typeof text !== 'string' || !text.trim()) {
    return null
  }

  const blocks = parseBlocks(text)

  return (
    <div className="markdown">
      {blocks.map((block, index) => {
        if (block.type === 'heading') {
          return createElement('h4', { key: index }, renderInline(block.text))
        }

        if (block.type === 'paragraph') {
          return <p key={index}>{renderInline(block.text)}</p>
        }

        if (block.type === 'list') {
          return createElement(
            block.ordered ? 'ol' : 'ul',
            { key: index },
            block.items.map((item, itemIndex) => (
              <li key={itemIndex}>{renderInline(item)}</li>
            )),
          )
        }

        if (block.type === 'table') {
          return (
            <div className="markdown-table-wrap" key={index}>
              <table>
                <thead>
                  <tr>
                    {block.header.map((cell, cellIndex) => (
                      <th key={cellIndex}>{renderInline(cell)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {block.rows.map((row, rowIndex) => (
                    <tr key={rowIndex}>
                      {row.map((cell, cellIndex) => (
                        <td key={cellIndex}>{renderInline(cell)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        }

        return null
      })}
    </div>
  )
}

export default MarkdownBlock
