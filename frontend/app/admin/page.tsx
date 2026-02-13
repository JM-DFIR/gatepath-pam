'use client';

import React, { useEffect, useState } from 'react';
import { ShieldAlert, Check, X, Clock, AlertTriangle, User, Building, Lock, RefreshCw } from 'lucide-react';

// --- Types ---
interface AdminRequest {
  request_id: string;
  user_email: string;
  user_department: string;
  system_name: string;
  status: string;
  risk_score: number;
  justification: string;
  requested_at: string;
  duration_minutes: number;
}

export default function AdminConsole() {
  const [requests, setRequests] = useState<AdminRequest[]>([]);
  const [loading, setLoading] = useState(true);

  // Default to localhost if env var is missing
  const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  const fetchPending = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('auth_token');
      
      // Fetch pending requests from the backend
      const res = await fetch(`${API_URL}/api/admin/requests/pending`, {
        headers: { 
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        }
      });
      
      if (res.ok) {
        setRequests(await res.json());
      } else {
        console.error("Failed to fetch admin data", res.status);
      }
    } catch (err) {
      console.error("Network error:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleDecision = async (id: string, action: string) => {
    const token = localStorage.getItem('auth_token');
    try {
        const res = await fetch(`${API_URL}/api/admin/requests/${id}/decide`, {
            method: 'PUT',
            headers: { 
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ action: action })
        });

        if (res.ok) {
            // Remove the item from the list immediately for snappy UI
            setRequests(prev => prev.filter(r => r.request_id !== id));
        } else {
            const err = await res.json();
            alert(`Action failed: ${err.detail || "Unknown error"}`);
        }
    } catch (e) {
        console.error("Decision error:", e);
        alert("Network error processing decision.");
    }
  };

  useEffect(() => { fetchPending(); }, []);

  // Helper: Risk Color Logic
  const getRiskColor = (score: number) => {
    if (score >= 80) return 'bg-red-100 text-red-800 border-red-200 ring-red-500'; // Critical
    if (score >= 50) return 'bg-orange-100 text-orange-800 border-orange-200 ring-orange-500'; // High
    return 'bg-blue-100 text-blue-800 border-blue-200 ring-blue-500'; // Medium
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8 font-sans text-neutral-900">
      <div className="max-w-6xl mx-auto">
        
        {/* Header */}
        <header className="mb-8 flex justify-between items-center bg-white p-6 rounded-xl border border-gray-200 shadow-sm">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <ShieldAlert className="h-8 w-8 text-indigo-600" />
              Security Command Center
            </h1>
            <p className="text-gray-500 mt-1 text-sm">Governance Queue • Tier 3 Interventions</p>
          </div>
          <div className="flex items-center gap-6">
             <div className="text-right">
                <div className="text-xs font-bold text-gray-400 uppercase tracking-wider">Pending Actions</div>
                <div className="text-2xl font-bold text-indigo-600">{requests.length}</div>
             </div>
             <button 
                onClick={fetchPending}
                className="p-2 bg-gray-100 hover:bg-gray-200 rounded-full text-gray-600 transition-colors"
             >
                <RefreshCw size={20} />
             </button>
          </div>
        </header>

        {loading ? (
          <div className="text-center py-20 text-gray-400 animate-pulse flex flex-col items-center gap-2">
             <RefreshCw className="animate-spin" size={32} />
             <span>Loading Governance Data...</span>
          </div>
        ) : requests.length === 0 ? (
          <div className="bg-white rounded-xl border border-dashed border-gray-300 p-16 text-center">
            <div className="bg-green-50 rounded-full h-20 w-20 flex items-center justify-center mx-auto mb-4">
                <Check className="h-10 w-10 text-green-600" />
            </div>
            <h3 className="text-xl font-bold text-gray-900">All Systems Secure</h3>
            <p className="text-gray-500 mt-2">No pending high-risk access requests.</p>
          </div>
        ) : (
          <div className="grid gap-6">
            {requests.map((req) => (
              <div key={req.request_id} className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden hover:shadow-md transition-shadow">
                <div className="flex flex-col md:flex-row">
                  
                  {/* Left: Risk Score Panel */}
                  <div className={`w-full md:w-32 p-6 flex flex-col items-center justify-center border-b md:border-b-0 md:border-r border-gray-100 bg-gray-50`}>
                    <span className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">Risk Score</span>
                    <div className={`h-16 w-16 rounded-full flex items-center justify-center text-xl font-bold border-4 ${getRiskColor(req.risk_score).replace('bg-', 'border-').replace('text-', 'text-')}`}>
                      {req.risk_score}
                    </div>
                    <span className="text-xs font-bold text-gray-500 mt-2 tracking-wide">
                        {req.risk_score >= 80 ? 'CRITICAL' : req.risk_score >= 50 ? 'ELEVATED' : 'MODERATE'}
                    </span>
                  </div>

                  {/* Middle: Request Context */}
                  <div className="flex-grow p-6">
                    <div className="flex justify-between items-start mb-4">
                      <div>
                        <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                           <Lock size={18} className="text-gray-400"/> {req.system_name}
                        </h3>
                        <div className="flex items-center gap-3 text-sm text-gray-500 mt-1">
                          <span className="flex items-center gap-1 font-medium text-gray-700"><User size={14}/> {req.user_email}</span>
                          <span className="h-1 w-1 bg-gray-300 rounded-full"></span>
                          <span className="flex items-center gap-1"><Building size={14}/> {req.user_department}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-1 text-xs font-bold text-gray-600 bg-gray-100 px-3 py-1 rounded-full border border-gray-200">
                        <Clock className="h-3 w-3" /> {req.duration_minutes} mins
                      </div>
                    </div>
                    
                    <div className="bg-amber-50 p-4 rounded-lg border border-amber-100">
                      <span className="text-xs font-bold text-amber-700 uppercase block mb-1">Justification</span>
                      <p className="text-sm text-gray-800 italic">"{req.justification}"</p>
                    </div>
                  </div>

                  {/* Right: Actions */}
                  <div className="w-full md:w-56 p-6 bg-gray-50 border-t md:border-t-0 md:border-l border-gray-100 flex flex-col justify-center gap-3">
                    <button 
                      onClick={() => handleDecision(req.request_id, 'approve')}
                      className="flex items-center justify-center gap-2 w-full px-4 py-3 bg-green-600 hover:bg-green-700 text-white text-sm font-bold rounded-lg transition-all shadow-sm active:scale-95"
                    >
                      <Check className="h-5 w-5" /> Approve Access
                    </button>
                    <button 
                      onClick={() => handleDecision(req.request_id, 'deny')}
                      className="flex items-center justify-center gap-2 w-full px-4 py-3 bg-white border border-gray-300 hover:bg-red-50 hover:text-red-700 hover:border-red-200 text-gray-700 text-sm font-bold rounded-lg transition-all active:scale-95"
                    >
                      <X className="h-5 w-5" /> Deny Request
                    </button>
                  </div>

                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}