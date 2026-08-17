"use client";

import { useAuth } from "@/contexts/AuthContext";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import {
  BrainCircuit,
  LogOut,
  Users,
  FileText,
  BarChart3,
  Mic,
  Settings,
  BookOpen,
  Tags,
  LayoutTemplate,
} from "lucide-react";
import Link from "next/link";

interface AppShellProps {
  children: React.ReactNode;
  requiredRoles?: string[];
}

export function AppShell({ children, requiredRoles }: AppShellProps) {
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  useEffect(() => {
    if (
      !isLoading &&
      isAuthenticated &&
      requiredRoles &&
      user &&
      !requiredRoles.includes(user.role)
    ) {
      // Redirect to appropriate home
      switch (user.role) {
        case "admin":
          router.push("/admin");
          break;
        case "recruiter":
          router.push("/interviews");
          break;
        case "interviewed":
          router.push("/candidate");
          break;
      }
    }
  }, [isLoading, isAuthenticated, user, requiredRoles, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-pulse text-slate-400">Loading...</div>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return null;
  }

  if (requiredRoles && !requiredRoles.includes(user.role)) {
    return null;
  }

  return (
    <div className="min-h-screen bg-slate-900 text-white">
      {/* Top Nav */}
      <header className="border-b border-white/10 bg-slate-900/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-14">
            {/* Logo */}
            <Link href="/" className="flex items-center gap-2">
              <BrainCircuit className="w-6 h-6 text-blue-400" />
              <span className="font-semibold text-sm">AI Interview</span>
            </Link>

            {/* Nav links based on role */}
            <nav className="flex items-center gap-1">
              {(user.role === "admin" || user.role === "recruiter") && (
                <>
                  <NavLink href="/interviews" icon={FileText}>
                    Interviews
                  </NavLink>
                  <NavLink href="/interviews/question-bank" icon={BookOpen}>
                    Question Bank
                  </NavLink>
                  <NavLink href="/interviews/templates" icon={LayoutTemplate}>
                    Templates
                  </NavLink>
                </>
              )}
              {user.role === "admin" && (
                <>
                  <NavLink href="/admin" icon={BarChart3}>
                    Dashboard
                  </NavLink>
                  <NavLink href="/admin/users" icon={Users}>
                    Users
                  </NavLink>
                  <NavLink href="/admin/taxonomy" icon={Tags}>
                    Taxonomy
                  </NavLink>
                </>
              )}
              {user.role === "interviewed" && (
                <NavLink href="/candidate" icon={Mic}>
                  My Interview
                </NavLink>
              )}
            </nav>

            {/* User menu */}
            <div className="flex items-center gap-3">
              <div className="text-right hidden sm:block">
                <div className="text-xs text-slate-400">{user.email}</div>
                <div className="text-xs font-medium text-blue-400 capitalize">
                  {user.role === "interviewed" ? "candidate" : user.role}
                </div>
              </div>
              <button
                onClick={logout}
                className="p-2 text-slate-400 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
                title="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {children}
      </main>
    </div>
  );
}

function NavLink({
  href,
  icon: Icon,
  children,
}: {
  href: string;
  icon: any;
  children: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-slate-300 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
    >
      <Icon className="w-4 h-4" />
      {children}
    </Link>
  );
}
