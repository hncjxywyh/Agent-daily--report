import { useRef, useCallback } from 'react'
import { useAppStore } from '../stores/appStore'

function getWsBaseUrl(): string {
  const params = new URLSearchParams(window.location.search)
  const port = params.get('port') || '8000'
  return `ws://127.0.0.1:${port}`
}

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const streamingContentRef = useRef<string>('')
  const setGenerating = useAppStore((s) => s.setGenerating)
  const setStage = useAppStore((s) => s.setStage)
  const addLog = useAppStore((s) => s.addLog)
  const setReportResult = useAppStore((s) => s.setReportResult)
  const showToast = useAppStore((s) => s.showToast)

  const generate = useCallback(
    (params: {
      repo: string
      from_date: string
      to_date: string
      provider?: string
      output?: string
      template?: string
    }) => {
      const wsUrl = `${getWsBaseUrl()}/ws/generate`
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws
      streamingContentRef.current = ''

      setGenerating(true)
      setStage('extracting')

      ws.onopen = () => {
        ws.send(JSON.stringify(params))
      }

      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data)
        switch (msg.type) {
          case 'stage':
            setStage(msg.stage)
            if (msg.message) {
              addLog('info', msg.message)
            }
            break
          case 'log':
            addLog(msg.level, msg.message)
            break
          case 'chunk':
            // Accumulate streaming content and show live preview
            streamingContentRef.current += msg.content
            setReportResult(streamingContentRef.current, null)
            break
          case 'done':
            setReportResult(msg.content, msg.report_path)
            setGenerating(false)
            setStage('done')
            showToast('日报生成成功!', 'success')
            ws.close()
            break
          case 'error':
            addLog('error', msg.message)
            setGenerating(false)
            setStage('error')
            showToast(`生成失败: ${msg.message}`, 'error')
            ws.close()
            break
        }
      }

      ws.onerror = () => {
        setGenerating(false)
        setStage('error')
        showToast('WebSocket 连接错误', 'error')
      }

      ws.onclose = () => {
        wsRef.current = null
      }
    },
    [setGenerating, setStage, addLog, setReportResult, showToast]
  )

  const cancel = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setGenerating(false)
  }, [setGenerating])

  return { generate, cancel }
}
