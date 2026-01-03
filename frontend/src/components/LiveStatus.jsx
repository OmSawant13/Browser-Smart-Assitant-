import { motion } from 'framer-motion'
import { CheckCircle2, XCircle, Loader2 } from 'lucide-react'

const LiveStatus = ({ status, currentTask, icon }) => {
  const getStatusColor = () => {
    switch (status) {
      case 'running':
        return 'border-blue-500 bg-blue-500/10'
      case 'completed':
        return 'border-green-500 bg-green-500/10'
      case 'error':
        return 'border-red-500 bg-red-500/10'
      default:
        return 'border-gray-500 bg-gray-500/10'
    }
  }

  const getStatusText = () => {
    switch (status) {
      case 'running':
        return 'Executing...'
      case 'completed':
        return 'Completed!'
      case 'error':
        return 'Error occurred'
      default:
        return 'Idle'
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`glass-strong rounded-2xl p-6 border-2 ${getStatusColor()} shadow-2xl`}
    >
      <div className="flex items-center gap-4 mb-4">
        {icon}
        <div>
          <h3 className="text-lg font-semibold">{getStatusText()}</h3>
          <p className="text-sm text-gray-400">Current Task Status</p>
        </div>
      </div>
      
      {currentTask && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mt-4 p-4 bg-slate-800/50 rounded-lg border border-white/10"
        >
          <p className="text-sm text-gray-300">{currentTask}</p>
        </motion.div>
      )}

      {status === 'running' && (
        <motion.div
          className="mt-4 h-2 bg-slate-800 rounded-full overflow-hidden"
        >
          <motion.div
            className="h-full bg-gradient-to-r from-blue-500 to-purple-500"
            initial={{ width: '0%' }}
            animate={{ width: '100%' }}
            transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
          />
        </motion.div>
      )}
    </motion.div>
  )
}

export default LiveStatus

