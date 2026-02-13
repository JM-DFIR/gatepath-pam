'use client';

import { useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';

function AuthSuccessContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  
  // Use the environment variable we saw in .env.local
  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  useEffect(() => {
    const token = searchParams.get('token');
    
    if (token) {
      // 1. Store Token
      localStorage.setItem('auth_token', token);
      
      // 2. Fetch User Profile
      fetch(`${API_URL}/auth/me`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      .then(res => {
        if (!res.ok) throw new Error('Failed to fetch user');
        return res.json();
      })
      .then(user => {
        // 3. Store User Data & Redirect
        console.log("✅ User verified:", user.email);
        localStorage.setItem('user', JSON.stringify(user));
        router.push('/dashboard');
      })
      .catch((err) => {
        console.error("❌ Login validation failed:", err);
        localStorage.removeItem('auth_token'); // Clean up bad token
        router.push('/login?error=validation_failed');
      });
    } else {
      router.push('/login?error=no_token');
    }
  }, [router, searchParams, API_URL]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-bg">
      <div className="text-center">
        <div className="w-12 h-12 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin mx-auto mb-4"></div>
        <p className="text-neutral-600 text-lg">Verifying credentials...</p>
      </div>
    </div>
  );
}

export default function AuthSuccess() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-gradient-bg">
        <div className="w-12 h-12 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin"></div>
      </div>
    }>
      <AuthSuccessContent />
    </Suspense>
  );
}``