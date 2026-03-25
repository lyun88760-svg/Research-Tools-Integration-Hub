'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';

interface AuthGuardProps {
  children: React.ReactNode;
  requireAuth?: boolean;
}

// Public routes that don't require login
const publicRoutes = ['/', '/tools', '/categories', '/login', '/register'];

export function AuthGuard({ children, requireAuth = true }: AuthGuardProps) {
  const router = useRouter();
  const { user, token } = useAuthStore();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check if user is logged in
    const isLoggedIn = !!user && !!token;

    if (requireAuth && !isLoggedIn) {
      // Save current path for redirect after login
      const currentPath = window.location.pathname;
      if (!publicRoutes.includes(currentPath)) {
        sessionStorage.setItem('redirectAfterLogin', currentPath);
      }
      router.push('/login');
    } else {
      setLoading(false);
    }
  }, [user, token, requireAuth, router]);

  // Show loading while checking
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-900"></div>
      </div>
    );
  }

  // If auth is required but user is not logged in, don't render children
  if (requireAuth && !user) {
    return null;
  }

  return <>{children}</>;
}
