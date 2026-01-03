import { motion } from 'framer-motion'

const StatsCard = ({ title, value, icon, color = 'blue' }) => {
  const colorClasses = {
    blue: 'from-blue-500/20 to-blue-600/20 border-blue-500/30 text-blue-400',
    green: 'from-green-500/20 to-green-600/20 border-green-500/30 text-green-400',
    red: 'from-red-500/20 to-red-600/20 border-red-500/30 text-red-400',
    purple: 'from-purple-500/20 to-purple-600/20 border-purple-500/30 text-purple-400',
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.05, y: -5 }}
      className={`glass rounded-xl p-6 border-2 bg-gradient-to-br ${colorClasses[color]} shadow-lg`}
    >
      <div className="flex items-center justify-between mb-2">
        <p className="text-sm font-medium text-gray-300">{title}</p>
        {icon}
      </div>
      <p className="text-3xl font-bold">{value}</p>
    </motion.div>
  )
}

export default StatsCard

