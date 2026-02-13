'use client';

import { motion } from 'framer-motion';
import Image from 'next/image';

export default function Logo({ size = 'md' }: { size?: 'sm' | 'md' | 'lg' }) {
  const sizes = {
    sm: { container: 32, image: 28, text: 'text-lg' },
    md: { container: 44, image: 40, text: 'text-2xl' },
    lg: { container: 56, image: 52, text: 'text-4xl' },
  };

  return (
    <motion.div 
      className="flex items-center gap-3"
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5 }}
    >
      {/* Logo Container with Gradient Background */}
      <motion.div
        className="relative flex items-center justify-center bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl shadow-lg p-1"
        style={{ 
          width: sizes[size].container,
          height: sizes[size].container 
        }}
        whileHover={{ 
          scale: 1.05,
          rotate: [0, -5, 5, 0],
        }}
        transition={{ type: 'spring', stiffness: 300 }}
      >
        <div className="bg-white rounded-lg p-0.5 w-full h-full flex items-center justify-center">
          <Image
            src="/images/logo.jpg"
            alt="GatePath Logo"
            width={sizes[size].image}
            height={sizes[size].image}
            className="rounded-md object-cover"
            priority
          />
        </div>
        <motion.div 
          className="absolute -top-1 -right-1 w-3 h-3 bg-success-500 rounded-full shadow-lg"
          animate={{ scale: [1, 1.2, 1] }}
          transition={{ duration: 2, repeat: Infinity }}
        />
      </motion.div>

      {/* Text Logo */}
      <div className={`font-display font-bold ${sizes[size].text}`}>
  <span className="bg-gradient-to-r from-primary-600 to-primary-800 bg-clip-text text-transparent font-extrabold">Gate</span>
  <span className="text-neutral-900">Path</span>
</div>
    </motion.div>
  );
}