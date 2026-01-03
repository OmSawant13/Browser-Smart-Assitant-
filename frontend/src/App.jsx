import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  Play, 
  Loader2, 
  CheckCircle2, 
  XCircle, 
  Globe, 
  Sparkles,
  Zap,
  History,
  Settings,
  Terminal
} from 'lucide-react'
import axios from 'axios'
import TaskForm from './components/TaskForm'
import TaskHistory from './components/TaskHistory'
import LiveStatus from './components/LiveStatus'
import StatsCard from './components/StatsCard'

function App() {
  const [tasks, setTasks] = useState([])
  const [currentTask, setCurrentTask] = useState(null)
  const [status, setStatus] = useState('idle') // idle, running, completed, error
  const [stats, setStats] = useState({
    total: 0,
    completed: 0,
    failed: 0,
    successRate: 100
  })
  const wsRef = useRef(null)

  useEffect(() => {
    // Connect to WebSocket with retry logic
    let ws = null
    let reconnectAttempts = 0
    const maxReconnectAttempts = 5
    
    const connectWebSocket = () => {
      // Don't reconnect if component is unmounting
      if (reconnectAttempts >= maxReconnectAttempts) {
        console.log('Max reconnection attempts reached')
        return
      }

      try {
        console.log('Attempting WebSocket connection...')
        ws = new WebSocket('ws://localhost:8000/ws')
        wsRef.current = ws

        ws.onopen = () => {
          console.log('✅ WebSocket connected successfully')
          reconnectAttempts = 0
          
          // Send a ping after connection
          setTimeout(() => {
            if (ws.readyState === WebSocket.OPEN) {
              try {
                ws.send(JSON.stringify({ type: 'ping' }))
              } catch (e) {
                console.error('Error sending ping:', e)
              }
            }
          }, 1000)
          
          // Set up keepalive ping every 20 seconds
          const keepAliveInterval = setInterval(() => {
            if (ws && ws.readyState === WebSocket.OPEN) {
              try {
                ws.send(JSON.stringify({ type: 'ping' }))
              } catch (e) {
                console.error('Error sending keepalive ping:', e)
                clearInterval(keepAliveInterval)
              }
            } else {
              clearInterval(keepAliveInterval)
            }
          }, 20000)
          
          // Store interval for cleanup
          if (wsRef.current) {
            wsRef.current._keepAliveInterval = keepAliveInterval
          }
        }

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            console.log('WebSocket message received:', data.type)
            handleWebSocketMessage(data)
          } catch (e) {
            console.error('Error parsing WebSocket message:', e, event.data)
          }
        }

        ws.onerror = (error) => {
          console.error('WebSocket error:', error)
          // Don't immediately reconnect on error, wait for onclose
        }

        ws.onclose = (event) => {
          console.log('WebSocket disconnected', event.code, event.reason)
          
          // Clear keepalive interval
          if (wsRef.current && wsRef.current._keepAliveInterval) {
            clearInterval(wsRef.current._keepAliveInterval)
          }
          
          wsRef.current = null
          
          // Reconnect if not normal closure (1000) and not manual close
          // 1006 = abnormal closure, should reconnect
          if (event.code !== 1000 && reconnectAttempts < maxReconnectAttempts) {
            reconnectAttempts++
            console.log(`Reconnecting... Attempt ${reconnectAttempts}/${maxReconnectAttempts}`)
            setTimeout(connectWebSocket, 2000 * reconnectAttempts)
          } else if (event.code === 1000) {
            console.log('WebSocket closed normally, not reconnecting')
          }
        }
      } catch (error) {
        console.error('WebSocket connection error:', error)
        wsRef.current = null
        if (reconnectAttempts < maxReconnectAttempts) {
          reconnectAttempts++
          setTimeout(connectWebSocket, 2000 * reconnectAttempts)
        }
      }
    }
    
    connectWebSocket()

    return () => {
      console.log('Cleaning up WebSocket connection...')
      if (wsRef.current) {
        try {
          // Clear keepalive interval
          if (wsRef.current._keepAliveInterval) {
            clearInterval(wsRef.current._keepAliveInterval)
          }
          // Close connection
          if (wsRef.current.readyState === WebSocket.OPEN || wsRef.current.readyState === WebSocket.CONNECTING) {
            wsRef.current.close(1000, 'Component unmounting')
          }
        } catch (e) {
          console.error('Error closing WebSocket:', e)
        }
        wsRef.current = null
      }
    }
  }, [])

  const handleWebSocketMessage = (data) => {
    switch (data.type) {
      case 'task_started':
        setStatus('running')
        setCurrentTask(data.task)
        break
      case 'task_completed':
        // Only mark as completed if success is explicitly true
        const isSuccess = data.success === true || (data.result && data.result.success === true)
        if (isSuccess) {
          setStatus('completed')
          setTasks(prev => [{...data, success: true, task: data.task || data.result?.task}, ...prev])
          updateStats(true)
          setTimeout(() => setStatus('idle'), 3000)
        } else {
          // Task failed even though it says completed
          setStatus('error')
          setTasks(prev => [{...data, success: false, task: data.task || data.result?.task, error: data.error || data.result?.error}, ...prev])
          updateStats(false)
          setTimeout(() => setStatus('idle'), 3000)
        }
        break
      case 'task_error':
        setStatus('error')
        setTasks(prev => [{...data, success: false, error: data.error}, ...prev])
        updateStats(false)
        setTimeout(() => setStatus('idle'), 3000)
        break
      case 'status':
        setCurrentTask(data.message)
        break
      case 'connected':
        console.log('WebSocket connected:', data.message)
        break
      case 'echo':
        // Ignore echo messages
        break
    }
  }

  const updateStats = (success) => {
    setStats(prev => {
      const newTotal = prev.total + 1
      const newCompleted = success ? prev.completed + 1 : prev.completed
      const newFailed = success ? prev.failed : prev.failed + 1
      return {
        total: newTotal,
        completed: newCompleted,
        failed: newFailed,
        successRate: newTotal > 0 ? Math.round((newCompleted / newTotal) * 100) : 100
      }
    })
  }

  const handleTaskSubmit = async (taskData) => {
    try {
      setStatus('running')
      setCurrentTask(taskData.task)
      
      const response = await axios.post('http://localhost:8000/api/tasks/execute', {
        task: taskData.task,
        url: taskData.url,
        use_ai: taskData.useAI
      })

      if (response.data.success) {
        setStatus('completed')
        setTasks(prev => [response.data, ...prev])
        updateStats(true)
      }
    } catch (error) {
      console.error('Task execution error:', error)
      setStatus('error')
      updateStats(false)
    } finally {
      setTimeout(() => setStatus('idle'), 3000)
    }
  }

  const getStatusIcon = () => {
    switch (status) {
      case 'running':
        return <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
      case 'completed':
        return <CheckCircle2 className="w-6 h-6 text-green-400" />
      case 'error':
        return <XCircle className="w-6 h-6 text-red-400" />
      default:
        return <Play className="w-6 h-6 text-purple-400" />
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      {/* Animated background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-1/2 -left-1/2 w-full h-full bg-gradient-to-br from-blue-500/20 via-purple-500/20 to-pink-500/20 rounded-full blur-3xl animate-pulse-slow"></div>
        <div className="absolute -bottom-1/2 -right-1/2 w-full h-full bg-gradient-to-tr from-purple-500/20 via-pink-500/20 to-blue-500/20 rounded-full blur-3xl animate-pulse-slow" style={{ animationDelay: '1s' }}></div>
      </div>

      <div className="relative z-10 container mx-auto px-4 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <div className="flex items-center justify-center gap-3 mb-4">
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
            >
              <Sparkles className="w-12 h-12 text-purple-400" />
            </motion.div>
            <h1 className="text-6xl font-bold gradient-text">
              Autonomous Browser Agent
            </h1>
            <motion.div
              animate={{ rotate: -360 }}
              transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
            >
              <Zap className="w-12 h-12 text-blue-400" />
            </motion.div>
          </div>
          <p className="text-xl text-gray-300 mt-4">
            AI-powered web automation that thinks, navigates, and completes tasks autonomously
          </p>
        </motion.div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <StatsCard
            title="Total Tasks"
            value={stats.total}
            icon={<Terminal className="w-5 h-5" />}
            color="blue"
          />
          <StatsCard
            title="Completed"
            value={stats.completed}
            icon={<CheckCircle2 className="w-5 h-5" />}
            color="green"
          />
          <StatsCard
            title="Failed"
            value={stats.failed}
            icon={<XCircle className="w-5 h-5" />}
            color="red"
          />
          <StatsCard
            title="Success Rate"
            value={`${stats.successRate}%`}
            icon={<Sparkles className="w-5 h-5" />}
            color="purple"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Task Panel */}
          <div className="lg:col-span-2 space-y-6">
            {/* Task Form */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="glass rounded-2xl p-8 shadow-2xl"
            >
              <div className="flex items-center gap-3 mb-6">
                <Globe className="w-6 h-6 text-blue-400" />
                <h2 className="text-2xl font-bold">New Task</h2>
              </div>
              <TaskForm onSubmit={handleTaskSubmit} />
            </motion.div>

            {/* Live Status */}
            <AnimatePresence>
              {status !== 'idle' && (
                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -20 }}
                >
                  <LiveStatus
                    status={status}
                    currentTask={currentTask}
                    icon={getStatusIcon()}
                  />
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Task History */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="glass rounded-2xl p-6 shadow-2xl"
            >
              <div className="flex items-center gap-3 mb-4">
                <History className="w-5 h-5 text-purple-400" />
                <h2 className="text-xl font-bold">Task History</h2>
              </div>
              <TaskHistory tasks={tasks} />
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default App

