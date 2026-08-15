"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { UserPlus, Shield, Ban, Check } from "lucide-react";

export default function AdminUsersPage() {
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);

  const { data: users, isLoading } = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => api.adminListUsers(),
  });

  const toggleActive = useMutation({
    mutationFn: ({
      userId,
      is_active,
    }: {
      userId: string;
      is_active: boolean;
    }) => api.adminUpdateUser(userId, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-users"] }),
  });

  return (
    <AppShell requiredRoles={["admin"]}>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">User Management</h1>
            <p className="text-slate-400 mt-1">
              Manage platform users and roles
            </p>
          </div>
          <Button onClick={() => setShowCreate(!showCreate)}>
            <UserPlus className="w-4 h-4 mr-2" />
            Add User
          </Button>
        </div>

        {/* Create form */}
        {showCreate && <CreateUserForm onClose={() => setShowCreate(false)} />}

        {/* Users table */}
        {isLoading ? (
          <div className="text-slate-400">Loading users...</div>
        ) : (
          <div className="bg-white/5 border border-white/10 rounded-xl overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/10 text-left text-xs text-slate-400 uppercase">
                  <th className="p-4">User</th>
                  <th className="p-4">Role</th>
                  <th className="p-4">Status</th>
                  <th className="p-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users?.map((user: any) => (
                  <tr
                    key={user.id}
                    className="border-b border-white/5 hover:bg-white/5"
                  >
                    <td className="p-4">
                      <div className="text-white font-medium">{user.name}</div>
                      <div className="text-xs text-slate-400">{user.email}</div>
                    </td>
                    <td className="p-4">
                      <Badge
                        variant="outline"
                        className={
                          user.role === "admin"
                            ? "border-purple-500/50 text-purple-400"
                            : user.role === "recruiter"
                            ? "border-blue-500/50 text-blue-400"
                            : "border-green-500/50 text-green-400"
                        }
                      >
                        {user.role === "interviewed" ? "candidate" : user.role}
                      </Badge>
                    </td>
                    <td className="p-4">
                      <Badge
                        variant="outline"
                        className={
                          user.is_active
                            ? "border-green-500/50 text-green-400"
                            : "border-red-500/50 text-red-400"
                        }
                      >
                        {user.is_active ? "Active" : "Disabled"}
                      </Badge>
                    </td>
                    <td className="p-4">
                      <button
                        onClick={() =>
                          toggleActive.mutate({
                            userId: user.id,
                            is_active: !user.is_active,
                          })
                        }
                        className="text-xs text-slate-400 hover:text-white transition-colors"
                      >
                        {user.is_active ? (
                          <span className="flex items-center gap-1">
                            <Ban className="w-3 h-3" /> Disable
                          </span>
                        ) : (
                          <span className="flex items-center gap-1">
                            <Check className="w-3 h-3" /> Enable
                          </span>
                        )}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}

function CreateUserForm({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("interviewed");
  const [error, setError] = useState("");

  const createUser = useMutation({
    mutationFn: () =>
      api.adminCreateUser({ email, name, password, role }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      onClose();
    },
    onError: (err: any) => setError(err.message),
  });

  return (
    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
      <h3 className="font-semibold mb-4">Create New User</h3>
      {error && (
        <div className="mb-3 text-sm text-red-400">{error}</div>
      )}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <input
          type="text"
          placeholder="Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
        />
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
        />
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
        />
        <select
          value={role}
          onChange={(e) => setRole(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
        >
          <option value="interviewed">Candidate</option>
          <option value="recruiter">Recruiter</option>
          <option value="admin">Admin</option>
        </select>
      </div>
      <div className="flex gap-2 mt-4">
        <Button onClick={() => createUser.mutate()} disabled={createUser.isPending}>
          {createUser.isPending ? "Creating..." : "Create User"}
        </Button>
        <Button variant="outline" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </div>
  );
}
