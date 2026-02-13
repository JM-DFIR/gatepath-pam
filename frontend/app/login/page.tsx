'use client';

import { motion } from 'framer-motion';
import { Shield, Activity, Building2, Lock, LogIn } from 'lucide-react';
import Logo from '@/components/Logo';
import Button from '@/components/Button';

export default function LoginPage() {
  const handleLogin = () => {
    window.location.href = 'http://localhost:8000/auth/login';
  };

  return (
    <div className="min-h-screen gradient-bg flex">
      <motion.div
        initial={{ opacity: 0, x: -50 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.6 }}
        className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-primary-600 via-primary-700 to-accent-600 p-12 flex-col justify-between relative overflow-hidden"
      >
        <div className="absolute inset-0 opacity-10">
          <motion.div
            animate={{
              scale: [1, 1.2, 1],
              rotate: [0, 90, 0],
            }}
            transition={{
              duration: 20,
              repeat: Infinity,
              ease: "linear"
            }}
            className="absolute top-1/4 left-1/4 w-96 h-96 bg-white rounded-full blur-3xl"
          />
          <motion.div
            animate={{
              scale: [1.2, 1, 1.2],
              rotate: [90, 0, 90],
            }}
            transition={{
              duration: 25,
              repeat: Infinity,
              ease: "linear"
            }}
            className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-white rounded-full blur-3xl"
          />
        </div>

        <div className="relative z-10">
          <div className="mb-8">
            <Logo size="lg" />
          </div>
          
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <h1 className="text-5xl font-bold text-white mb-6 leading-tight">
              Secure Privileged<br />Access Management
            </h1>
            <p className="text-xl text-primary-100 mb-8 leading-relaxed">
              Enterprise-grade session gateway platform for real estate professionals.
              Control, monitor, and audit all privileged access in real-time.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.6 }}
            className="grid grid-cols-2 gap-4"
          >
            {[
              { icon: Shield, text: 'Zero Trust Security' },
              { icon: Activity, text: 'Real-time Monitoring' },
              { icon: Building2, text: 'Multi-tenant Support' },
              { icon: Lock, text: 'Audit Compliance' },
            ].map((feature, index) => (
              <motion.div
                key={index}
                whileHover={{ scale: 1.05 }}
                className="flex items-center gap-3 bg-white/10 backdrop-blur-sm rounded-lg p-4"
              >
                <feature.icon className="text-white" size={24} />
                <span className="text-white font-medium">{feature.text}</span>
              </motion.div>
            ))}
          </motion.div>
        </div>

        <div className="relative z-10 text-primary-100">
          <p className="text-sm">
            © 2024 GatePath PASGP. All rights reserved.
          </p>
        </div>
      </motion.div>

      <div className="w-full lg:w-1/2 flex items-center justify-center p-8">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.5 }}
          className="w-full max-w-md"
        >
          <div className="lg:hidden mb-8 flex justify-center">
            <Logo size="md" />
          </div>

          <div className="card text-center">
            <div className="mb-8">
              <h2 className="text-3xl font-bold text-neutral-900 mb-2">Welcome to GatePath</h2>
              <p className="text-neutral-600">Sign in with your organization account</p>
            </div>

            <div className="mb-8">
              <div className="w-20 h-20 mx-auto bg-primary-100 rounded-full flex items-center justify-center mb-4">
                <Shield className="text-primary-600" size={40} />
              </div>
              <p className="text-sm text-neutral-600">
                Secure authentication powered by<br />
                <span className="font-semibold text-neutral-900">OpenID Connect</span>
              </p>
            </div>

            <Button
              variant="primary"
              fullWidth
              icon={LogIn}
              iconPosition="right"
              onClick={handleLogin}
            >
              Sign In with SSO
            </Button>

            <div className="mt-6 p-4 bg-neutral-50 rounded-lg">
              <p className="text-xs text-neutral-600">
                🔒 Your credentials are managed by your identity provider.<br />
                GatePath never stores or handles passwords.
              </p>
            </div>
          </div>

          <p className="mt-6 text-center text-sm text-neutral-600">
            Need access?{' '}
            <button 
              type="button"
              onClick={() => alert('Contact admin@propertypro.com for account provisioning')}
              className="text-primary-600 hover:text-primary-700 font-semibold"
            >
              Contact Admin
            </button>
          </p>
        </motion.div>
      </div>
    </div>
  );
}