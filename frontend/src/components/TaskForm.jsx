import { useState } from 'react'
import { motion } from 'framer-motion'
import { Send, Link, Sparkles } from 'lucide-react'

const TaskForm = ({ onSubmit }) => {
  const [task, setTask] = useState('')
  const [url, setUrl] = useState('')
  const [useAI, setUseAI] = useState(true)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (task.trim()) {
      onSubmit({
        task: task.trim(),
        url: url.trim() || null,
        useAI
      })
      setTask('')
      setUrl('')
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div>
        <label className="block text-sm font-medium text-gray-300 mb-2">
          Task Description
        </label>
        <textarea
          value={task}
          onChange={(e) => setTask(e.target.value)}
          placeholder="e.g., Search for 'best AI tools' on Google and extract the top 5 results"
          className="w-full px-4 py-3 bg-slate-800/50 border border-white/10 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent resize-none"
          rows={4}
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-300 mb-2 flex items-center gap-2">
          <Link className="w-4 h-4" />
          Starting URL (Optional)
        </label>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://example.com"
          className="w-full px-4 py-3 bg-slate-800/50 border border-white/10 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 focus:border-transparent"
        />
      </div>

      <div className="flex items-center gap-3">
        <input
          type="checkbox"
          id="useAI"
          checked={useAI}
          onChange={(e) => setUseAI(e.target.checked)}
          className="w-5 h-5 rounded border-white/20 bg-slate-800/50 text-purple-500 focus:ring-purple-500"
        />
        <label htmlFor="useAI" className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer">
          <Sparkles className="w-4 h-4 text-purple-400" />
          Use AI Planning
        </label>
      </div>

      <motion.button
        type="submit"
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        className="w-full px-6 py-4 bg-gradient-to-r from-purple-600 to-blue-600 rounded-lg font-semibold text-white flex items-center justify-center gap-2 hover:from-purple-500 hover:to-blue-500 transition-all glow-purple"
      >
        <Send className="w-5 h-5" />
        Execute Task
      </motion.button>
    </form>
  )
}

export default TaskForm

