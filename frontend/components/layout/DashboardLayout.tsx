'use client';

import { ReactNode, useState } from 'react';
import { 
  LayoutDashboard, 
  FileText, 
  Activity, 
  Settings, 
  LogOut,
  Menu,
  X,
  Bell,
  User,
  Search
} from 'lucide-react';
import Logo from '../Logo';
import { motion, AnimatePresence } from 'framer-motion';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

interface DashboardLayoutProps {
  children: ReactNode;
}

const menuItems = [
  { icon: LayoutDashboard, label: 'Dashboard', href: '/dashboard' },
  { icon: FileText, label: 'Access Requests', href: '/dashboard/requests' },
  { icon: Activity, label: 'Active Sessions', href: '/dashboard/sessions' },
  { icon: Settings, label: 'Settings', href: '/dashboard/settings' },
];

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-gradient-bg">
      {/* Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.aside
            initial={{ x: -280 }}
            animate={{ x: 0 }}
            exit={{ x: -280 }}
            transition={{ type: 'spring', damping: 25 }}
            className="fixed left-0 top-0 h-screen w-70 bg-white border-r border-neutral-200 shadow-lg z-50"
          >
            <div className="p-6 border-b border-neutral-200">
              <Logo size="md" />
            </div>

            <nav className="p-4 space-y-2">
              {menuItems.map((item) => {
                const Icon = item.icon;
                const isActive = pathname === item.href;
                
                return (
                  <Link key={item.href} href={item.href}>
                    <motion.div
                      className={`
                        flex items-center gap-3 px-4 py-3 rounded-lg cursor-pointer transition-all
                        ${isActive 
                          ? 'bg-primary-50 text-primary-700 font-medium' 
                          : 'text-neutral-700 hover:bg-neutral-100'
                        }
                      `}
                      whileHover={{ x: 4 }}
                      whileTap={{ scale: 0.98 }}
                    >
                      <Icon size={20} />
                      <span>{item.label}</span>
                    </motion.div>
                  </Link>
                );
              })}
            </nav>

            <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-neutral-200">
              <motion.button
                className="flex items-center gap-3 px-4 py-3 rounded-lg text-danger-600 hover:bg-danger-50 w-full transition-all"
                whileHover={{ x: 4 }}
                whileTap={{ scale: 0.98 }}
              >
                <LogOut size={20} />
                <span className="font-medium">Logout</span>
              </motion.button>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>

      {/* Main Content */}
      <div className={`transition-all duration-300 ${sidebarOpen ? 'ml-70' : 'ml-0'}`}>
        {/* Top Bar */}
        <header className="bg-white border-b border-neutral-200 sticky top-0 z-40 shadow-sm">
          <div className="px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <motion.button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="p-2 hover:bg-neutral-100 rounded-lg"
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
              </motion.button>

              <div className="relative hidden md:block">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-neutral-400" size={20} />
                <input
                  type="text"
                  placeholder="Search..."
                  className="pl-10 pr-4 py-2 bg-neutral-100 rounded-lg border-0 focus:ring-2 focus:ring-primary-200 w-80"
                />
              </div>
            </div>

            <div className="flex items-center gap-4">
              <motion.button
                className="relative p-2 hover:bg-neutral-100 rounded-lg"
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                <Bell size={22} />
                <span className="absolute top-1 right-1 w-2 h-2 bg-danger-500 rounded-full" />
              </motion.button>

              <motion.div
                className="flex items-center gap-3 px-3 py-2 hover:bg-neutral-100 rounded-lg cursor-pointer"
                whileHover={{ scale: 1.02 }}
              >
                <div className="w-9 h-9 bg-primary-600 rounded-full flex items-center justify-center">
                  <User size={20} className="text-white" />
                </div>
                <div className="hidden md:block">
                  <div className="text-sm font-semibold">John Doe</div>
                  <div className="text-xs text-neutral-500">Admin</div>
                </div>
              </motion.div>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="p-6">
          {children}
        </main>
      </div>
    </div>
  );
}