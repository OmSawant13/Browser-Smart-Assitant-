import { motion } from 'framer-motion'
import { CheckCircle2, XCircle, Clock } from 'lucide-react'

const TaskHistory = ({ tasks }) => {
  if (tasks.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400">
        <Clock className="w-12 h-12 mx-auto mb-3 opacity-50" />
        <p>No tasks executed yet</p>
      </div>
    )
  }

  return (
    <div className="space-y-3 max-h-96 overflow-y-auto">
      {tasks.map((task, index) => (
        <motion.div
          key={index}
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: index * 0.1 }}
          className="p-4 bg-slate-800/50 rounded-lg border border-white/10 hover:border-purple-500/50 transition-all"
        >
          <div className="flex items-start gap-3">
            {task.success !== false ? (
              <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
            ) : (
              <XCircle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
            )}
            <div className="flex-1 min-w-0">
              <p className="text-sm text-gray-200 truncate">
                {task.task || task.message || 'Task executed'}
              </p>
              {task.url && (
                <p className="text-xs text-gray-400 mt-1 truncate">
                  {task.url}
                </p>
              )}
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  )
}

export default TaskHistory

