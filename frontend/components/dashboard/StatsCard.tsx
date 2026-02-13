'use client';

import { motion } from 'framer-motion';
import { LucideIcon } from 'lucide-react';
import { ReactNode } from 'react';

interface StatsCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'increase' | 'decrease' | 'neutral';
  icon: LucideIcon;
  iconColor: string;
  iconBg: string;
  trend?: ReactNode;
}

export default function StatsCard({
  title,
  value,
  change,
  changeType = 'neutral',
  icon: Icon,
  iconColor,
  iconBg,
  trend,
}: StatsCardProps) {
  const changeColors = {
    increase: 'text-success-600',
    decrease: 'text-danger-600',
    neutral: 'text-neutral-600',
  };

  return (
    <motion.div
      className="card card-hover"
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.2 }}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-neutral-600 mb-1">{title}</p>
          <h3 className="text-3xl font-bold text-neutral-900 mb-2">{value}</h3>
          {change && (
            <p className={`text-sm font-medium ${changeColors[changeType]}`}>
              {change}
            </p>
          )}
        </div>
        
        <motion.div
          className={`p-3 rounded-xl ${iconBg}`}
          whileHover={{ rotate: [0, -10, 10, 0] }}
          transition={{ duration: 0.5 }}
        >
          <Icon className={iconColor} size={24} strokeWidth={2} />
        </motion.div>
      </div>

      {trend && (
        <div className="mt-4 pt-4 border-t border-neutral-100">
          {trend}
        </div>
      )}
    </motion.div>
  );
}