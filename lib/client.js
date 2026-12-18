/**
 * dsh-tripo3d — browser half.
 *
 * A compact switch seated in the conversation header (top-left of the main
 * panel, outside the left sidebar). Turning it on persists Tripo mode on the
 * Host, which immediately opens the built-in browser on Tripo 3D and raises
 * the login dialog; the Host also injects the Tripo-modeling rule into the
 * agent's system prompt while the switch is on.
 */
window.__ModuleLoader__.load({
  id: "dsh-tripo3d",
  factory: (require) => {
    var module = { exports: {} }
    var exports = module.exports
    Object.defineProperty(exports, Symbol.toStringTag, { value: "Module" })

    const react = require("react")
    const h = react.createElement
    const { useEffect, useRef, useState } = react

    const name = "dsh-tripo3d"
    const inject = ["slots"]
    const STYLE_ID = "dsh-tripo3d-style"
    const STATE_ROUTE = "/dsh-tripo3d/state"
    const TOGGLE_ROUTE = "/dsh-tripo3d/toggle"
    const SWITCH_HEADER = "x-dsh-tripo3d"
    const LOGIN_URL = "https://studio.tripo3d.com/event"

    const CSS = `
.dsh-tripo3d-root {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-inline-end: 6px;
  vertical-align: middle;
  -webkit-app-region: no-drag;
}
.dsh-tripo3d-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 7px 0 5px;
  border: 1px solid var(--dsw-alias-border-l2, rgba(128,128,128,.32));
  border-radius: 999px;
  background: var(--dsw-alias-bg-layer-1, transparent);
  color: var(--dsw-alias-label-primary, inherit);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  transition: background-color .14s ease, border-color .14s ease, box-shadow .14s ease, opacity .14s ease;
  -webkit-app-region: no-drag;
}
.dsh-tripo3d-toggle:hover:not(:disabled) {
  background: var(--dsw-alias-interactive-bg-hover, rgba(128,128,128,.14));
}
.dsh-tripo3d-toggle:active:not(:disabled) {
  background: var(--dsw-alias-interactive-bg-active, rgba(128,128,128,.22));
}
.dsh-tripo3d-toggle:focus-visible {
  outline: var(--dsw-focus-ring-width, 2px) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary, #4f8cff));
  outline-offset: 2px;
}
.dsh-tripo3d-toggle:disabled {
  cursor: default;
  opacity: .65;
}
.dsh-tripo3d-toggle.is-on {
  border-color: var(--dsw-alias-brand-primary, #4f8cff);
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--dsw-alias-brand-primary, #4f8cff) 22%, transparent);
}
.dsh-tripo3d-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  flex: 0 0 auto;
  border-radius: 5px;
  background: #111;
  color: #ffd400;
}
.dsh-tripo3d-label {
  letter-spacing: .01em;
}
.dsh-tripo3d-state {
  min-width: 18px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: .03em;
  color: var(--dsw-alias-label-tertiary, var(--dsw-alias-label-secondary, #888));
}
.dsh-tripo3d-toggle.is-on .dsh-tripo3d-state {
  color: var(--dsw-alias-brand-primary, #4f8cff);
}
.dsh-tripo3d-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 28px;
  height: 16px;
  padding: 2px;
  flex: 0 0 auto;
  border-radius: 999px;
  background: var(--dsw-alias-border-l3, #555);
  transition: background-color .14s ease;
}
.dsh-tripo3d-toggle.is-on .dsh-tripo3d-switch {
  background: var(--dsw-alias-brand-primary, #4f8cff);
}
.dsh-tripo3d-thumb {
  display: block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 2px rgba(0,0,0,.28);
  transition: transform .14s ease;
}
.dsh-tripo3d-toggle.is-on .dsh-tripo3d-thumb {
  transform: translateX(12px);
}
.dsh-tripo3d-error {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  flex: 0 0 auto;
  border-radius: 50%;
  border: 1px solid var(--dsw-alias-state-error-primary, #e5484d);
  color: var(--dsw-alias-state-error-primary, #e5484d);
  background: transparent;
  font-size: 10px;
  font-weight: 700;
  line-height: 1;
  cursor: help;
}
.dsh-tripo3d-sr {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
`

    // The sessions snapshot is keyed by id; the session visible in the main
    // view is the one retained by mainView (the same rule the shell's document
    // title uses). There is no top-level `current` field.
    const selectCurrentSession = (state) => {
      if (!state || !state.byId) return undefined
      const sessions = Object.values(state.byId)
      const active = sessions.find((session) => session && ((session.retainedBy && session.retainedBy.mainView) || 0) > 0)
      return active && active.id ? active.id : undefined
    }

    // Belt-and-braces fallback: the Conversation body publishes its session id
    // on `data-conversation-session`. Reading it at click time avoids sending a
    // stale or absent hook value to the Host's browser hand-off.
    const readSessionIdFromDom = () => {
      try {
        const element = document.querySelector("[data-conversation-session]")
        const value = element && element.getAttribute("data-conversation-session")
        return typeof value === "string" && /^session-[A-Za-z0-9_-]+$/.test(value) ? value : undefined
      } catch {
        return undefined
      }
    }

    function installStyles() {
      let style = document.getElementById(STYLE_ID)
      if (!style) {
        style = document.createElement("style")
        style.id = STYLE_ID
        document.head.appendChild(style)
      }
      style.textContent = CSS
      return () => {
        if (style && style.parentNode) style.parentNode.removeChild(style)
      }
    }

    async function readState() {
      const response = await fetch(STATE_ROUTE, {
        method: "GET",
        headers: { accept: "application/json" },
        cache: "no-store",
      })
      const data = await response.json().catch(() => undefined)
      if (!response.ok || !data || data.ok !== true) {
        throw new Error((data && data.error) || `HTTP ${response.status}`)
      }
      return data
    }

    async function writeToggle(enabled, sessionId) {
      const headers = {
        "content-type": "application/json",
        accept: "application/json",
        [SWITCH_HEADER]: "1",
      }
      const body = { enabled }
      if (sessionId) body.sessionId = sessionId
      const response = await fetch(TOGGLE_ROUTE, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
        cache: "no-store",
      })
      const data = await response.json().catch(() => undefined)
      if (!response.ok || !data || data.ok !== true) {
        throw new Error((data && data.error) || `HTTP ${response.status}`)
      }
      return data
    }

    function CubeMark() {
      return h(
        "span",
        { className: "dsh-tripo3d-mark", "aria-hidden": "true" },
        h(
          "svg",
          { width: 13, height: 13, viewBox: "0 0 24 24", fill: "none", focusable: "false" },
          h("path", {
            d: "M12 2.4 20 6.9v10.2L12 21.6 4 17.1V6.9L12 2.4Z",
            stroke: "currentColor",
            strokeWidth: 1.8,
            strokeLinejoin: "round",
          }),
          h("path", {
            d: "M4.4 7.1 12 11.6l7.6-4.5M12 11.6v9.6",
            stroke: "currentColor",
            strokeWidth: 1.8,
            strokeLinejoin: "round",
            strokeLinecap: "round",
          }),
        ),
      )
    }

    function TripoToggle(props) {
      const useSessions = props && props.useSessions
      const currentSessionId = typeof useSessions === "function"
        ? useSessions(selectCurrentSession)
        : undefined
      const sessionIdRef = useRef(currentSessionId)
      sessionIdRef.current = currentSessionId

      const [enabled, setEnabled] = useState(false)
      const [loaded, setLoaded] = useState(false)
      const [busy, setBusy] = useState(false)
      const [error, setError] = useState("")
      const [notice, setNotice] = useState("")
      const mountedRef = useRef(true)
      const busyRef = useRef(false)
      busyRef.current = busy
      const noticeTimerRef = useRef(null)
      const channelRef = useRef(null)

      const announce = (text) => {
        setNotice(text || "")
        if (noticeTimerRef.current) {
          clearTimeout(noticeTimerRef.current)
          noticeTimerRef.current = null
        }
        if (text) {
          noticeTimerRef.current = setTimeout(() => {
            if (mountedRef.current) setNotice("")
          }, 4500)
        }
      }

      const refresh = () => {
        return readState()
          .then((data) => {
            if (!mountedRef.current) return
            setEnabled(data.enabled === true)
            setLoaded(true)
            setError("")
          })
          .catch((reason) => {
            if (!mountedRef.current) return
            setLoaded(true)
            setError(reason && reason.message ? reason.message : String(reason))
          })
      }

      useEffect(() => {
        mountedRef.current = true
        refresh()
        const onFocus = () => { refresh() }
        window.addEventListener("focus", onFocus)
        const timer = setInterval(() => {
          if (document.visibilityState === "visible") refresh()
        }, 20000)
        try {
          if (typeof BroadcastChannel === "function") {
            const channel = new BroadcastChannel("dsh-tripo3d")
            channel.onmessage = (event) => {
              const data = event && event.data
              if (data && typeof data.enabled === "boolean" && mountedRef.current) {
                setEnabled(data.enabled)
                setError("")
              }
            }
            channelRef.current = channel
          }
        } catch {
          // BroadcastChannel is an optional cross-window nicety.
        }
        return () => {
          mountedRef.current = false
          window.removeEventListener("focus", onFocus)
          clearInterval(timer)
          if (noticeTimerRef.current) clearTimeout(noticeTimerRef.current)
          if (channelRef.current) {
            try { channelRef.current.close() } catch { /* ignore */ }
            channelRef.current = null
          }
        }
      }, [])

      const broadcast = (next) => {
        try {
          if (channelRef.current) channelRef.current.postMessage({ enabled: next })
        } catch {
          // ignore
        }
      }

      const onToggle = async () => {
        if (!loaded || busyRef.current) return
        const next = !enabled
        setBusy(true)
        setError("")
        try {
          const activeSessionId = sessionIdRef.current || readSessionIdFromDom()
          const data = await writeToggle(next, activeSessionId)
          if (!mountedRef.current) return
          const nowEnabled = data.enabled === true
          setEnabled(nowEnabled)
          broadcast(nowEnabled)
          if (nowEnabled) {
            announce("Tripo 3D 已开启，正在内置浏览器打开登录页")
          } else {
            announce("Tripo 3D 已关闭")
          }
        } catch (reason) {
          if (!mountedRef.current) return
          const message = reason && reason.message ? reason.message : String(reason)
          setError(message)
        } finally {
          if (mountedRef.current) setBusy(false)
        }
      }

      const statusText = busy ? "…" : enabled ? "ON" : "OFF"
      const title = error
        ? `Tripo 3D 操作失败：${error}`
        : enabled
          ? "Tripo 3D 建模模式已开启：所有建模请求由 Tripo 3D 完成并产出 .blend；点击关闭"
          : "Tripo 3D 建模模式已关闭：点击开启，自动打开内置浏览器登录 Tripo 3D"
      const ariaLabel = `Tripo 3D 建模模式：${enabled ? "已开启" : "已关闭"}`

      return h(
        "div",
        { className: "dsh-tripo3d-root" },
        h(
          "button",
          {
            type: "button",
            role: "switch",
            "aria-checked": enabled ? "true" : "false",
            "aria-label": ariaLabel,
            "aria-busy": busy ? "true" : "false",
            title,
            disabled: !loaded || busy,
            className: "dsh-tripo3d-toggle" + (enabled ? " is-on" : ""),
            onClick: onToggle,
          },
          h(CubeMark),
          h("span", { className: "dsh-tripo3d-label" }, "Tripo 3D"),
          h("span", { className: "dsh-tripo3d-state", "aria-hidden": "true" }, statusText),
          h(
            "span",
            { className: "dsh-tripo3d-switch", "aria-hidden": "true" },
            h("span", { className: "dsh-tripo3d-thumb" }),
          ),
        ),
        error
          ? h(
              "span",
              {
                className: "dsh-tripo3d-error",
                role: "img",
                "aria-label": `错误：${error}`,
                title: error,
              },
              "!",
            )
          : null,
        h(
          "span",
          { className: "dsh-tripo3d-sr", role: "status", "aria-live": "polite" },
          error || notice || (enabled ? "Tripo 3D 建模模式已开启" : "Tripo 3D 建模模式已关闭"),
        ),
      )
    }

    function apply(ctx) {
      const disposeStyles = installStyles()
      if (typeof ctx.effect === "function") {
        ctx.effect(() => () => disposeStyles(), "dsh-tripo3d: styles")
      }
      ctx.slots.inject("conversation.header.leading", () => ctx.slots.register({
        name: "conversation.header.leading",
        id: "dsh-tripo3d",
        order: 0,
      }, TripoToggle))
    }

    exports.name = name
    exports.inject = inject
    exports.apply = apply
    return module.exports
  },
})
