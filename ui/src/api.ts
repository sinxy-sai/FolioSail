export interface LocalFile {
  path: string
  name: string
  size: number
  dir: boolean
}
export interface Entry {
  path: string
  time: number
  name: string
  type: string
  project?: string
}
export interface Conversion extends LocalFile {
  target: string
  state: 'ready' | 'busy' | 'ok' | 'failed'
  result?: Result
  error?: string
}
export interface Result {
  path: string
  size: number
  notes: string[]
}
export interface Device {
  browser: string
  codex: string
  engine: string
}
export interface PageInfo {
  number: number
  total: number
  done: number
  warning: string
  figures: number
}
export interface Project {
  project: string
  name: string
  title: string
  count: number
  done: number
  total: number
  figures: number
  revision: number
  pages: PageInfo[]
  glossary: string
}
export interface Block {
  id: string
  kind: string
  translate: boolean
  translation: string
  source: string
  image?: string
  bbox: number[]
}
export interface Page {
  number: number
  blocks: Block[]
  width: number
  height: number
  previewData: string
  revision: number
  warning: string
}
declare global {
  interface Window {
    go: {
      main: {
        App: {
          Pick: (kind: string, start: string) => Promise<string[] | null>
          Inputs: () => Promise<string[] | null>
          Editing: (changed: boolean) => Promise<void>
          Open: (path: string, folder: boolean) => Promise<void>
          Files: (paths: string[]) => Promise<LocalFile[]>
          Run: (request: string) => Promise<string>
          Copy: (text: string) => Promise<void>
        }
      }
    }
    runtime: {
      OnFileDrop: (cb: (x: number, y: number, paths: string[]) => void, dropTarget: boolean) => void
      EventsOn: (event: string, cb: (current: number, total: number) => void) => void
    }
  }
}
export const host = window.go?.main?.App
export async function run<T>(op: string, args: Record<string, unknown> = {}): Promise<T> {
  if (!host) throw Error('请通过 Windows 客户端打开此界面。')
  return JSON.parse(await host.Run(JSON.stringify({ op, ...args })))
}
export const targets: Record<string, string[]> = {
  md: ['pdf', 'html'],
  markdown: ['pdf', 'html'],
  png: ['pdf', 'jpeg'],
  jpeg: ['png', 'pdf'],
  jpg: ['png', 'pdf'],
  docx: ['pdf'],
  mobi: ['pdf'],
  htm: ['pdf'],
  html: ['pdf'],
}
export const ext = (p: string) => (p.split('.').at(-1) || '').toLowerCase()
export const basename = (p: string) => p.split(/[\\/]/).at(-1) || p
export const size = (bytes: number) =>
  bytes < 1024
    ? bytes + ' B'
    : bytes < 1048576
      ? (bytes / 1024).toFixed(1) + ' KB'
      : (bytes / 1048576).toFixed(1) + ' MB'
export const labels: Record<string, string> = {
  text: '正文',
  'section-header': '小节标题',
  title: '标题',
  picture: '插图',
  caption: '图表说明',
  table: '表格',
  formula: '公式',
  scan: '整页图像',
  'page-header': '页眉',
  'page-footer': '页脚',
  'list-item': '列表',
  footnote: '脚注',
}
export const progress = (p: Pick<Project, 'total' | 'done'>) =>
  p.total ? Math.round((100 * p.done) / p.total) : 100
