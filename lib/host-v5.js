/**
 * dsh-tripo3d — Host half.
 *
 * Owns the persisted Tripo 3D mode switch, the HTTP endpoints the chat-header
 * toggle talks to, the automatic built-in-browser hand-off to Tripo's login
 * dialog, and the system-prompt rule that routes every modeling request in
 * this DSH installation through Tripo 3D while the switch is on.
 */
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import path from 'node:path'

export const name = 'dsh-tripo3d'
export const inject = ['webServer', 'tools']

const TRIPO_STUDIO_URL = 'https://studio.tripo3d.com/event'
const TRIPO_GENERATE_URL = 'https://studio.tripo3d.com/workspace/generate'
const ROUTE_PREFIX = '/dsh-tripo3d'
const SWITCH_HEADER = 'x-dsh-tripo3d'
const SWITCH_HEADER_VALUE = '1'
const SKILL_NAME = 'tripo-3d'

function dshHome() {
  return process.env.DSH_HOME || path.join(homedir(), '.dsh')
}

function stateDir() {
  return path.join(dshHome(), 'tripo3d')
}

function stateFile() {
  return path.join(stateDir(), 'state.json')
}

function skillDir() {
  return path.join(dshHome(), 'skills', SKILL_NAME)
}

function skillEntry() {
  return path.join(skillDir(), 'SKILL.md')
}

function defaultState() {
  return {
    version: 1,
    enabled: false,
    updatedAt: null,
    openedAt: null,
    loginPromptedAt: null,
    browserOwner: null,
    browserSession: null,
  }
}

function loadState() {
  const base = defaultState()
  try {
    if (!existsSync(stateFile())) return base
    const raw = JSON.parse(readFileSync(stateFile(), 'utf8'))
    if (!raw || typeof raw !== 'object') return base
    return {
      ...base,
      enabled: raw.enabled === true,
      updatedAt: typeof raw.updatedAt === 'string' ? raw.updatedAt : null,
      openedAt: typeof raw.openedAt === 'string' ? raw.openedAt : null,
      loginPromptedAt: typeof raw.loginPromptedAt === 'string' ? raw.loginPromptedAt : null,
      browserOwner: typeof raw.browserOwner === 'string' ? raw.browserOwner : null,
      browserSession: typeof raw.browserSession === 'string' ? raw.browserSession : null,
    }
  } catch {
    return base
  }
}

function saveState(state) {
  try {
    mkdirSync(stateDir(), { recursive: true })
    writeFileSync(stateFile(), JSON.stringify(state, null, 2), 'utf8')
  } catch {
    // A state-file write failure must not crash the Host; the in-memory state
    // still governs the current process.
  }
}

function safeErrorMessage(error) {
  const raw = error instanceof Error ? error.message : String(error || 'unknown error')
  return raw.replace(/\s+/g, ' ').trim().slice(0, 500)
}

function validOwner(value) {
  return typeof value === 'string'
    && /^session-[A-Za-z0-9_-]{1,160}$/.test(value)
    ? value
    : 'tripo3d'
}

function findBlender() {
  const explicit = process.env.BLENDER_PATH
  if (explicit && existsSync(explicit)) return explicit
  const candidates = []
  const programFiles = process.env.ProgramFiles || 'C:\\Program Files'
  const foundation = path.join(programFiles, 'Blender Foundation')
  try {
    if (existsSync(foundation)) {
      const versions = readdirSync(foundation, { withFileTypes: true })
        .filter(entry => entry.isDirectory())
        .map(entry => entry.name)
        .sort((a, b) => b.localeCompare(a, undefined, { numeric: true }))
      for (const version of versions) {
        candidates.push(path.join(foundation, version, 'blender.exe'))
      }
    }
  } catch {
    // fall through to known locations
  }
  candidates.push(
    'C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe',
    'C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe',
    'C:\\Program Files\\Blender Foundation\\Blender 5.0\\blender.exe',
    'C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe',
  )
  for (const candidate of candidates) {
    try {
      if (existsSync(candidate)) return candidate
    } catch {
      // ignore
    }
  }
  return ''
}

/**
 * The page-side script that raises Tripo's login dialog. It is deliberately
 * conservative: it only clicks a visible top-level button whose exact label is
 * a login/sign-up action, and it does nothing if a login dialog is already up
 * or the human is already signed in.
 */
const LOGIN_DIALOG_SCRIPT = `(() => {
  const norm = (value) => String(value || '').replace(/\\s+/g, ' ').trim();
  const loginText = /欢迎使用\\s*Tripo|微信登录|使用邮箱继续|使用 Google|使用密码|Sign in|Log in|Sign up|Continue with email/i;
  const dialogs = Array.from(document.querySelectorAll('[role="dialog"]'));
  const loginOpen = dialogs.some((dialog) => {
    const text = norm(dialog.innerText);
    if (!loginText.test(text)) return false;
    const rect = dialog.getBoundingClientRect();
    if (rect.width < 200 || rect.height < 200) return false;
    const style = getComputedStyle(dialog);
    return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
  });
  if (loginOpen) return { clicked: false, alreadyOpen: true };
  const candidates = Array.from(document.querySelectorAll('button, a'));
  const target = candidates.find((element) => {
    const rect = element.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return false;
    return /^(注册\\s*\\/\\s*登录|注册|登录|Sign in|Log in|Sign up|Sign up \\/ Log in)$/i.test(norm(element.innerText));
  });
  if (!target) return { clicked: false, alreadyOpen: false };
  target.click();
  return { clicked: true, alreadyOpen: false, label: norm(target.innerText) };
})()`

/** True only when a real, measurable login dialog is on screen. */
// The .com site opens a WeChat login pane and the .ai site opens a
// Google / email / social choice pane. Neither first pane necessarily has an
// input element, so an input must NOT be required here.
const LOGIN_VISIBLE_SCRIPT = `(() => {
  const loginText = /欢迎使用\\s*Tripo|微信登录|使用邮箱继续|使用 Google|使用密码|Sign in|Log in|Sign up|Continue with email/i;
  const dialogs = Array.from(document.querySelectorAll('[role="dialog"]'));
  return dialogs.some((dialog) => {
    if (!loginText.test(dialog.innerText || '')) return false;
    const rect = dialog.getBoundingClientRect();
    if (rect.width < 200 || rect.height < 200) return false;
    const style = getComputedStyle(dialog);
    return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
  });
})()`

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms))
}

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload)
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'content-length': Buffer.byteLength(body),
  })
  res.end(body)
}

async function readJsonBody(req, limit = 64 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0
    const chunks = []
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > limit) {
        reject(new Error('request body too large'))
        req.destroy()
        return
      }
      chunks.push(Buffer.from(chunk))
    })
    req.on('end', () => {
      try {
        const text = Buffer.concat(chunks).toString('utf8')
        resolve(text ? JSON.parse(text) : {})
      } catch {
        reject(new Error('invalid JSON'))
      }
    })
    req.on('error', reject)
  })
}

export function apply(ctx) {
  let state = loadState()

  const getBrowser = () => {
    try {
      return ctx.get('browser') || ctx.browser
    } catch {
      return undefined
    }
  }

  async function ensureBrowserSession(owner) {
    const browser = getBrowser()
    if (!browser || typeof browser.open !== 'function') {
      throw new Error('内置浏览器服务不可用（dsh-builtin-browser 未加载）')
    }
    let session = state.browserSession
    if (state.browserOwner !== owner || !session || typeof browser.exists !== 'function' || !browser.exists(session)) {
      session = await browser.open(owner)
      state.browserSession = session
      state.browserOwner = owner
      saveState(state)
    }
    return { browser, session }
  }

  async function waitForLoginDialog(browser, session, url, timeoutMs = 25000) {
    try {
      await browser.waitFor(session, { url, loaded: true, timeoutMs })
    } catch {
      // The page may still be usable; the click attempt below is harmless.
    }
    // Tripo remembers the last open settings popover; it can sit above the
    // login modal even though both are in the DOM. Escape closes the popover
    // so the login dialog is actually what the human sees.
    try {
      if (typeof browser.key === 'function') {
        await browser.key(session, { key: 'Escape' })
        await sleep(250)
      }
    } catch {
      // Escape is a best-effort cleanup; a missing keyboard route is fine.
    }
    let prompted = false
    for (let attempt = 0; attempt < 3; attempt += 1) {
      try {
        const result = await browser.execute(session, {
          script: LOGIN_DIALOG_SCRIPT,
          timeoutMs: 10000,
        })
        const value = result && result.ok === true ? result.value : undefined
        if (value && (value.clicked === true || value.alreadyOpen === true)) {
          await sleep(500)
          let visible = false
          try {
            const check = await browser.execute(session, {
              script: LOGIN_VISIBLE_SCRIPT,
              timeoutMs: 5000,
            })
            visible = !!(check && check.ok === true && check.value === true)
          } catch {
            // treat as not yet visible and retry
          }
          if (visible) {
            prompted = true
            break
          }
        }
      } catch {
        // Try again after a short pause; SPA hydration may still be settling.
      }
      await sleep(1400)
    }
    state.loginPromptedAt = prompted ? new Date().toISOString() : state.loginPromptedAt
    saveState(state)
    return prompted
  }

  async function openTripo(owner, page = 'login', { awaitLoginPrompt = false } = {}) {
    const { browser, session } = await ensureBrowserSession(owner)
    const url = page === 'generate' ? TRIPO_GENERATE_URL : TRIPO_STUDIO_URL
    await browser.openUrl(session, { url })
    state.openedAt = new Date().toISOString()
    saveState(state)
    const loginPrompt = waitForLoginDialog(browser, session, page === 'generate' ? TRIPO_GENERATE_URL : TRIPO_STUDIO_URL)
    if (awaitLoginPrompt) {
      const loginPrompted = await loginPrompt
      return { session, url, loginPrompted }
    }
    loginPrompt.catch(() => {})
    return { session, url, loginPrompted: false }
  }

  function publicState(extra = {}) {
    return {
      ok: true,
      enabled: state.enabled,
      updatedAt: state.updatedAt,
      openedAt: state.openedAt,
      studioUrl: TRIPO_STUDIO_URL,
      generateUrl: TRIPO_GENERATE_URL,
      skillInstalled: existsSync(skillEntry()),
      browserAvailable: !!getBrowser(),
      ...extra,
    }
  }

  // ── HTTP routes used by the chat-header toggle ───────────────────────────
  ctx.effect(() => ctx.webServer.register({
    kind: 'prefix',
    path: ROUTE_PREFIX,
    handler: async (req, res) => {
      try {
        const requestUrl = new URL(req.url, 'http://127.0.0.1')
        const subpath = requestUrl.pathname.slice(ROUTE_PREFIX.length).replace(/\/+$/, '') || '/'
        if (subpath === '/state' && req.method === 'GET') {
          return sendJson(res, 200, publicState())
        }
        if (subpath === '/toggle' && req.method === 'POST') {
          if (String(req.headers[SWITCH_HEADER] || '') !== SWITCH_HEADER_VALUE) {
            return sendJson(res, 403, { ok: false, error: 'missing-switch-header' })
          }
          if (!String(req.headers['content-type'] || '').toLowerCase().startsWith('application/json')) {
            return sendJson(res, 415, { ok: false, error: 'json-required' })
          }
          const body = await readJsonBody(req)
          if (typeof body.enabled !== 'boolean') {
            return sendJson(res, 400, { ok: false, error: 'enabled-must-be-boolean' })
          }
          if (body.enabled) {
            const owner = validOwner(body.sessionId)
            try {
              await openTripo(owner, 'login')
            } catch (error) {
              return sendJson(res, 502, {
                ...publicState(),
                ok: false,
                enabled: false,
                error: safeErrorMessage(error),
              })
            }
            state.enabled = true
            state.updatedAt = new Date().toISOString()
            saveState(state)
            return sendJson(res, 200, publicState({ browserOpened: true }))
          }
          state.enabled = false
          state.updatedAt = new Date().toISOString()
          saveState(state)
          return sendJson(res, 200, publicState({ browserOpened: false }))
        }
        return sendJson(res, 404, { ok: false, error: 'not-found' })
      } catch (error) {
        return sendJson(res, 500, { ok: false, error: safeErrorMessage(error) })
      }
    },
  }), 'dsh-tripo3d: state and toggle routes')

  // ── Prompt rule: active only while the switch is on ──────────────────────
  ctx.inject(['systemPrompt'], (promptCtx) => {
    promptCtx.effect(() => promptCtx.systemPrompt.context({
      name: 'dsh-tripo3d:mode',
      order: 78,
      text: () => {
        if (!state.enabled) return ''
        return [
          '[Tripo 3D 建模模式：已开启]',
          '用户当前要求的所有 3D 建模动作（角色、道具、武器、载具、场景物件、建筑等任何 3D 资产）都必须通过内置浏览器操作 Tripo 3D（https://studio.tripo3d.com/event）来完成：由 Tripo 3D 生成模型，不允许用本地脚本、Blender Python 或寻找替代模型来绕过。',
          '开始前必须调用 skill 工具加载 `tripo-3d` skill，并严格按其中的提示词方法、省积分流程和验收清单执行。可用 `tripo3d_status` 确认模式与工具路径。',
          'Tripo 账号登录由用户在自动打开的内置浏览器里完成；不得索要密码、代填密码或绕过验证。未确认登录时不要点击会消耗积分的生成按钮。',
          '每次建模完成并验收后，必须用 Blender 生成真实的 `.blend` 工程文件，放在当前会话工作区内，并用 `present` 呈现该 .blend（可同时呈现预览图）。',
        ].join('\n')
      },
    }), 'dsh-tripo3d: active-mode system prompt')
  })

  // ── Small human-in-the-loop helpers for the agent ────────────────────────
  ctx.effect(() => ctx.tools.register({
    name: 'tripo3d_status',
    description: 'Check the DSH Tripo 3D mode switch, skill installation, Blender path and browser availability. Read-only; call before starting a Tripo modeling task when Tripo mode is on.',
    parameters: { type: 'object', properties: {}, additionalProperties: false },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          enabled: { type: 'boolean' },
          mode: { type: 'string' },
          updatedAt: { type: 'string' },
          studioUrl: { type: 'string' },
          generateUrl: { type: 'string' },
          skillInstalled: { type: 'boolean' },
          skillPath: { type: 'string' },
          scriptDir: { type: 'string' },
          blenderPath: { type: 'string' },
          browserAvailable: { type: 'boolean' },
        },
        required: ['enabled', 'mode', 'studioUrl', 'generateUrl', 'skillInstalled', 'skillPath', 'scriptDir', 'browserAvailable'],
      },
      render: (_args, value) => [{
        type: 'text',
        text: [
          `Tripo 3D mode: ${value.enabled ? 'ON' : 'OFF'} (${value.mode})`,
          `Studio: ${value.studioUrl}`,
          `Skill: ${value.skillInstalled ? value.skillPath : 'not installed'}`,
          `Blender: ${value.blenderPath || 'not found'}`,
          `Built-in browser: ${value.browserAvailable ? 'available' : 'unavailable'}`,
        ].join('\n'),
      }],
    },
    async execute() {
      return {
        enabled: state.enabled,
        mode: state.enabled ? 'on' : 'off',
        updatedAt: state.updatedAt || '',
        studioUrl: TRIPO_STUDIO_URL,
        generateUrl: TRIPO_GENERATE_URL,
        skillInstalled: existsSync(skillEntry()),
        skillPath: skillEntry(),
        scriptDir: path.join(skillDir(), 'scripts'),
        blenderPath: findBlender(),
        browserAvailable: !!getBrowser(),
      }
    },
  }), 'dsh-tripo3d: tripo3d_status tool')

  ctx.effect(() => ctx.tools.register({
    name: 'tripo3d_open_browser',
    description: 'Open or bring forward the built-in browser on Tripo 3D for the current conversation. page "login" opens the Tripo Studio home and raises the login dialog; page "generate" opens the 3D generation workspace. It does not change the Tripo mode switch. Use when the Tripo page was closed or the user asked to sign in.',
    parameters: {
      type: 'object',
      properties: {
        page: {
          type: 'string',
          enum: ['login', 'generate'],
          description: 'Which Tripo 3D page to open. Defaults to login.',
        },
      },
      additionalProperties: false,
    },
    output: {
      schema: {
        type: 'object',
        additionalProperties: false,
        properties: {
          ok: { type: 'boolean' },
          page: { type: 'string' },
          url: { type: 'string' },
          browserOpened: { type: 'boolean' },
          loginPrompted: { type: 'boolean' },
          hint: { type: 'string' },
          error: { type: 'string' },
        },
        required: ['ok', 'page', 'browserOpened'],
      },
      render: (_args, value) => [{
        type: 'text',
        text: value.ok
          ? `Opened ${value.url}${value.loginPrompted ? ' and raised the login dialog' : ''}.`
          : `Could not open Tripo 3D: ${value.error || 'unknown error'}`,
      }],
    },
    async execute(args, exec) {
      const page = args && args.page === 'generate' ? 'generate' : 'login'
      try {
        const owner = validOwner(exec && exec.agent && exec.agent.id)
        const opened = await openTripo(owner, page, { awaitLoginPrompt: true })
        return {
          ok: true,
          page,
          url: opened.url,
          browserOpened: true,
          loginPrompted: opened.loginPrompted,
          hint: opened.loginPrompted
            ? 'Ask the human to finish signing in inside the built-in browser, then continue after they confirm.'
            : 'If the human is not signed in yet, ask them to use the login button in the Tripo page.',
        }
      } catch (error) {
        return {
          ok: false,
          page,
          browserOpened: false,
          error: safeErrorMessage(error),
        }
      }
    },
  }), 'dsh-tripo3d: tripo3d_open_browser tool')

  ctx.logger?.info?.(`[dsh-tripo3d] ready (mode=${state.enabled ? 'on' : 'off'}, skill=${existsSync(skillEntry()) ? 'installed' : 'missing'})`)
}
