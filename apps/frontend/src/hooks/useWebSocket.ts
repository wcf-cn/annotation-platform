import { useEffect, useRef, useCallback, useState } from 'react'
import { io, Socket } from 'socket.io-client'
import { useAuthStore } from '../stores/auth'

interface UseWebSocketOptions {
  projectId?: string
  onMessage?: (event: string, data: Record<string, unknown>) => void
  onConnect?: () => void
  onDisconnect?: () => void
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const { projectId, onMessage, onConnect, onDisconnect } = options
  const { accessToken } = useAuthStore()
  const socketRef = useRef<Socket | null>(null)
  const [isConnected, setIsConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const connect = useCallback(() => {
    if (!accessToken) return

    const wsUrl = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'

    socketRef.current = io(wsUrl, {
      path: '/ws',
      auth: { token: accessToken },
      transports: ['websocket'],
    })

    socketRef.current.on('connect', () => {
      setIsConnected(true)
      setError(null)
      onConnect?.()

      // Join project room if specified
      if (projectId) {
        socketRef.current?.emit('join_project', { project_id: projectId })
      }
    })

    socketRef.current.on('disconnect', () => {
      setIsConnected(false)
      onDisconnect?.()
    })

    socketRef.current.on('connect_error', (err) => {
      setError(err.message)
    })

    socketRef.current.onAny((event: string, data: Record<string, unknown>) => {
      onMessage?.(event, data)
    })
  }, [accessToken, projectId, onMessage, onConnect, onDisconnect])

  const disconnect = useCallback(() => {
    if (socketRef.current) {
      socketRef.current.disconnect()
      socketRef.current = null
      setIsConnected(false)
    }
  }, [])

  const joinProject = useCallback((newProjectId: string) => {
    if (socketRef.current && isConnected) {
      socketRef.current.emit('join_project', { project_id: newProjectId })
    }
  }, [isConnected])

  const leaveProject = useCallback((projectToLeave: string) => {
    if (socketRef.current && isConnected) {
      socketRef.current.emit('leave_project', { project_id: projectToLeave })
    }
  }, [isConnected])

  useEffect(() => {
    connect()
    return () => disconnect()
  }, [connect, disconnect])

  return {
    isConnected,
    error,
    joinProject,
    leaveProject,
    disconnect,
    reconnect: connect,
  }
}

// Hook for notifications
export function useNotifications() {
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [unreadCount, setUnreadCount] = useState(0)

  const addNotification = useCallback((notification: Omit<Notification, 'id' | 'timestamp' | 'read'>) => {
    const newNotification: Notification = {
      ...notification,
      id: crypto.randomUUID(),
      timestamp: new Date().toISOString(),
      read: false,
    }
    setNotifications((prev) => [newNotification, ...prev].slice(0, 100))
    setUnreadCount((prev) => prev + 1)
  }, [])

  const markAsRead = useCallback((id: string) => {
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, read: true } : n))
    )
    setUnreadCount((prev) => Math.max(0, prev - 1))
  }, [])

  const markAllAsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })))
    setUnreadCount(0)
  }, [])

  const clearNotifications = useCallback(() => {
    setNotifications([])
    setUnreadCount(0)
  }, [])

  return {
    notifications,
    unreadCount,
    addNotification,
    markAsRead,
    markAllAsRead,
    clearNotifications,
  }
}

export interface Notification {
  id: string
  type: 'info' | 'success' | 'warning' | 'error'
  title: string
  message: string
  timestamp: string
  read: boolean
  data?: Record<string, unknown>
}
